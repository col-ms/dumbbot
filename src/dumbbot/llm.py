"""Qwen chat engine using Transformers GGUF support."""

import logging
import threading
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer

from dumbbot.config import Config

logger = logging.getLogger(__name__)
DEFAULT_SYSTEM_PROMPT = "You are Dumbbot, a chat bot in a Discord server."


class QwenEngine:
    def __init__(self, config: Config):
        self.config = config
        self._lock = threading.Lock()
        self.device = torch.device(
            ("cuda" if torch.cuda.is_available() else "cpu")
            if config.device == "auto"
            else config.device
        )
        dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16}.get(
            config.torch_dtype,
            torch.float16 if self.device.type == "cuda" else torch.float32,
        )
        path = Path(config.model_id)
        source, filename = (
            (str(path.parent), path.name)
            if path.suffix.lower() == ".gguf"
            else (config.model_id, config.gguf_file)
        )
        logger.info("Loading %s from %s", filename, source)
        self.tokenizer = AutoTokenizer.from_pretrained(source, gguf_file=filename)
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
        self.model = AutoModelForCausalLM.from_pretrained(
            source, gguf_file=filename, dtype=dtype
        ).to(self.device)
        self.model.eval()

    def generate(self, messages: list[dict[str, str]], stream: bool = False) -> str:
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(
            prompt, return_tensors="pt", add_special_tokens=False
        ).to(self.device)
        kwargs = {
            "max_new_tokens": self.config.max_new_tokens,
            "pad_token_id": self.tokenizer.pad_token_id,
        }
        if self.config.temperature > 0:
            kwargs.update(
                do_sample=True,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
            )
        else:
            kwargs["do_sample"] = False
        if stream:
            kwargs["streamer"] = TextStreamer(
                self.tokenizer, skip_prompt=True, skip_special_tokens=True
            )
        with self._lock, torch.inference_mode():
            output = self.model.generate(**inputs, **kwargs)
        return self.tokenizer.decode(
            output[0, inputs["input_ids"].shape[1] :], skip_special_tokens=True
        ).strip()
