"""Entry point.

uv run dumbbot            -> run the Discord bot
uv run dumbbot --local    -> interactive CLI chat
"""

import argparse
import logging
from dataclasses import replace

from dumbbot.config import load_config
from dumbbot.llm import DEFAULT_SYSTEM_PROMPT, QwenEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="dumbbot",
        description="Discord chat bot powered by Qwen1.5-0.5B.",
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="chat with the model in the CLI instead of running the Discord bot",
    )
    parser.add_argument(
        "--model",
        metavar="ID_OR_PATH",
        help="override MODEL_ID (GGUF repository id or local GGUF file)",
    )
    parser.add_argument(
        "--system",
        metavar="PROMPT",
        default=DEFAULT_SYSTEM_PROMPT,
        help="system prompt for --local mode",
    )
    parser.add_argument(
        "--max-tokens", type=int, metavar="N", help="override MAX_NEW_TOKENS"
    )
    parser.add_argument(
        "--temperature", type=float, metavar="T", help="override TEMPERATURE"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config()

    # Apply CLI overrides
    overrides: dict = {}
    if args.model:
        overrides["model_id"] = args.model
    if args.max_tokens is not None:
        overrides["max_new_tokens"] = args.max_tokens
    if args.temperature is not None:
        overrides["temperature"] = args.temperature
    if overrides:
        config = replace(config, **overrides)

    engine = QwenEngine(config)

    if args.local:
        from .cli import run_cli

        run_cli(engine, args.system)
    else:
        from .bot import DumbBot

        if not config.discord_token:
            raise SystemExit(
                "No DISCORD_TOKEN found. Copy .env.example to .env and set it."
            )
        bot = DumbBot(config, engine)
        bot.run(config.discord_token)


if __name__ == "__main__":
    main()
