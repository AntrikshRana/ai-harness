from app.harness.context_manager import ContextManager
from app.memory.long_term import LongTermMemory


class MemoryManager:
    def __init__(self, max_messages: int = 20, max_characters: int = 6000):
        self.context = ContextManager(
            max_messages=max_messages,
            max_characters=max_characters,
        )
        self.long_term = LongTermMemory()

    def add_turn(self, user_message: str, assistant_message: str) -> None:
        self.context.add_user_message(user_message)
        self.context.add_assistant_message(assistant_message)

    def remember(self, content: str, source: str = "conversation") -> dict:
        return self.long_term.remember(content, source)

    def retrieve_long_term(self, query: str, limit: int = 5) -> list[dict]:
        return self.long_term.search(query, limit=limit)

    def build_context(self) -> str:
        return self.context.build_context()