from app.memory.conversation import ConversationMemory


class ContextManager:
    def __init__(self, max_messages: int = 20, max_characters: int = 6000):
        self.conversation = ConversationMemory(max_messages=max_messages)
        self.max_characters = max_characters

    def add_user_message(self, content: str) -> None:
        self.conversation.add("user", content)

    def add_assistant_message(self, content: str) -> None:
        self.conversation.add("assistant", content)

    def build_context(self) -> str:
        messages = self.conversation.get_messages()
        sections = [
            f"{message['role'].capitalize()}: {message['content']}"
            for message in messages
        ]
        context = "\n".join(sections)
        if len(context) > self.max_characters:
            context = context[-self.max_characters:]
            first_newline = context.find("\n")
            if first_newline >= 0:
                context = context[first_newline + 1:]
        return context

    def clear(self) -> None:
        self.conversation.clear()