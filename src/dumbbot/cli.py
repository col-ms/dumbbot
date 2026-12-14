import time

from dumbbot.llm import DEFAULT_SYSTEM_PROMPT, QwenEngine
from dumbbot.memory import ChatMemory

HELP_TEXT = """\
Type a message and press Enter to chat.

Commands:
  /clear          reset conversation history
  /system <text>  set a new system prompt
  /save <file>    save the conversation to a text file
  /help           show this help
  /exit (or Ctrl+C / Ctrl+D)  quit
"""


def run_cli(engine: QwenEngine, system_prompt: str) -> None:
    memory = ChatMemory(max_messages=engine.config.memory_max_messages)
    conversation_path = None  # set via /save

    print("╭────────────────────────────────────────╮")
    print("│            dumbbot (local)             │")
    print("╰────────────────────────────────────────╯")
    print(f"Model: {engine.config.model_id}")
    print(f"System prompt: {system_prompt}")
    print("Type /help for commands, /exit to quit.\n")

    def log(line: str) -> None:
        if conversation_path:
            with open(conversation_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    while True:
        try:
            user_input = input("you > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue

        # --- commands ---
        if user_input.startswith("/"):
            cmd, _, arg = user_input.partition(" ")
            if cmd in ("/exit", "/quit"):
                break
            elif cmd == "/clear":
                memory.clear_all()
                print("(history cleared)\n")
                continue
            elif cmd == "/system":
                if arg.strip():
                    system_prompt = arg.strip()
                    print(f"(system prompt set: {system_prompt})\n")
                else:
                    print(system_prompt + "\n")
                continue
            elif cmd == "/save":
                conversation_path = arg.strip() or "conversation.txt"
                with open(conversation_path, "w", encoding="utf-8") as f:
                    f.write(f"# system: {system_prompt}\n")
                print(f"(saving to {conversation_path})\n")
                continue
            elif cmd == "/help":
                print(HELP_TEXT)
                continue
            else:
                print(f"unknown command: {cmd}  (/help)\n")
                continue

        # --- chat ---
        history = memory.get(0)
        messages = [
            {"role": "system", "content": system_prompt},
            *history,
            {"role": "user", "content": user_input},
        ]

        start = time.perf_counter()
        try:
            reply = engine.generate(messages, stream=True)
        except KeyboardInterrupt:
            print("\n(interrupted)\n")
            continue
        elapsed = time.perf_counter() - start

        print(f"\n\ndumbbot > {reply}") # TODO update local formatting
        print(f"[{elapsed:.1f}s]")
        memory.add(0, "user", user_input)
        memory.add(0, "assistant", reply)
        log(f"\n# you\n{user_input}\n\n# dumbbot\n{reply}\n")
        print()


if __name__ == "__main__":
    from dumbbot.config import load_config

    cfg = load_config()
    engine = QwenEngine(cfg)
    run_cli(engine, DEFAULT_SYSTEM_PROMPT)
