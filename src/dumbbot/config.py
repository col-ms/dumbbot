import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path.cwd() / ".env")


def _env(key: str, default: str) -> str:
    return os.getenv(key, default)


@dataclass
class Config:
    # Discord
    discord_token: str
    require_mention: bool

    # Model
    model_id: str
    gguf_file: str
    device: str
    torch_dtype: str
    max_new_tokens: int
    temperature: float
    top_p: float

    # Memory
    memory_max_messages: int


def load_config() -> Config:
    return Config(
        discord_token=_env("DISCORD_TOKEN", ""),
        require_mention=_env("REQUIRE_MENTION", "false").lower()
        in ("1", "true", "yes"),
        # GGUF quantizations are served by llama.cpp, not Transformers.
        model_id=_env("MODEL_ID", "Qwen/Qwen1.5-0.5B-Chat-GGUF"),
        gguf_file=_env("GGUF_FILE", "qwen1_5-0_5b-chat-q4_k_m.gguf"),
        device=_env("DEVICE", "auto").lower(),
        torch_dtype=_env("TORCH_DTYPE", "auto").lower(),
        max_new_tokens=int(_env("MAX_NEW_TOKENS", "256")),
        temperature=float(_env("TEMPERATURE", "0.7")),
        top_p=float(_env("TOP_P", "0.95")),
        memory_max_messages=int(_env("MEMORY_MAX_MESSAGES", "20")),
    )
