# dumbbot

A Discord chat bot powered by **Qwen1.5-0.5B-Chat**, served locally with
Hugging Face `transformers` + PyTorch.

## Setup (using [uv](https://docs.astral.sh/uv/))

```bash
# 1. Install dependencies
uv sync

# 2. Configure
copy .env.example .env      # Windows  (cp on Linux/macOS)
# -> set DISCORD_TOKEN in .env

# 3. Run
uv run dumbbot
```

On first run, the Q4_K_M GGUF is downloaded from `Qwen/Qwen1.5-0.5B-Chat-GGUF`
and cached. Set `MODEL_ID` to a local GGUF file to use a local copy. Transformers
dequantizes GGUF weights when loading, so inference uses floating point memory.

## Discord setup

1. Create an application at <https://discord.com/developers/applications>
2. Add a bot, copy the token into `.env` as `DISCORD_TOKEN`
3. Enable **Message Content Intent** under Bot settings
4. Invite the bot with the `bot` and `applications.commands` scopes

## Usage

- **Mention the bot** or **reply to it** → it answers in the channel
- **`/dumb <message>`** → chat with the bot via slash command
- **`/clearchat`** → wipe the bot's per-channel memory
- **`/ping`** → pong

With `REQUIRE_MENTION=true`, the bot only replies when mentioned or replied to.

## Configuration

All settings live in `.env` (see `.env.example` for defaults):

| Variable | Default | Description |
|---|---|---|
| `DISCORD_TOKEN` | — | Bot token (required) |
| `MODEL_ID` | `Qwen/Qwen1.5-0.5B-Chat-GGUF` | GGUF repository id or local GGUF file |
| `DEVICE` | `auto` | `auto`, `cuda`, or `cpu` |
| `TORCH_DTYPE` | `auto` | `auto`, `float16`, `bfloat16` |
| `MAX_NEW_TOKENS` | `256` | Max tokens generated per reply |
| `TEMPERATURE` | `0.7` | Sampling temperature |
| `TOP_P` | `0.95` | Nucleus sampling top-p |
| `MEMORY_MAX_MESSAGES` | `20` | Rolling context per channel |
| `REQUIRE_MENTION` | `false` | Only respond when mentioned/replied |

## Project layout

```
dumbbot/
├── src/dumbbot/   # package: entry point, bot, model, configuration and memory
├── pyproject.toml # uv project definition
└── .env.example   # configuration template
```

> 0.5B params → runs fine on CPU, though GPU is noticeably snappier.
