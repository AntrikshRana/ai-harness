from datetime import datetime, timezone


class LongTermMemory:
    def __init__(self):
        self._entries: list[dict] = []

    def remember(self, content: str, source: str = "conversation") -> dict:
        if not content:
            raise ValueError("content cannot be empty")
        entry = {
            "content": content,
            "source": source,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._entries.append(entry)
        return entry

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if limit <= 0:
            return []
        terms = set(query.lower().split())
        scored = []
        for entry in self._entries:
            text = entry["content"].lower()
            score = sum(term in text for term in terms)
            if score:
                scored.append((score, entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [entry for _, entry in scored[:limit]]

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)