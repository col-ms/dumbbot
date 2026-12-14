from collections import defaultdict, deque


class ChatMemory:
    """Stores rolling conversation history keyed by channel id."""

    def __init__(self, max_messages: int = 20):
        self.max_messages = max_messages
        self._history: dict[int, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=max_messages)
        )

    def add(self, channel_id: int, role: str, content: str) -> None:
        self._history[channel_id].append({"role": role, "content": content})

    def get(self, channel_id: int) -> list[dict[str, str]]:
        return list(self._history[channel_id])

    def clear(self, channel_id: int) -> None:
        self._history.pop(channel_id, None)

    def clear_all(self) -> None:
        self._history.clear()
