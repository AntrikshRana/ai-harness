from collections import deque
from datetime import datetime, timezone


class ConversationMemory:
    def __init__(self, max_messages: int = 20):
        if max_messages <= 0:
            raise ValueError("max_messages must be greater than zero")
        self.max_messages = max_messages
        self._messages = deque(maxlen=max_messages)

    def add(self, role: str, content: str) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be 'user' or 'assistant'")
        if not content:
            return
        self._messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_messages(self) -> list[dict]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()