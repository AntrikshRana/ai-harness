from app.harness.context_manager import ContextManager
from app.harness.memory_manager import MemoryManager
from app.memory.conversation import ConversationMemory
from app.memory.long_term import LongTermMemory


def test_conversation_memory_limits_messages():
    memory = ConversationMemory(max_messages=2)

    memory.add("user", "first")
    memory.add("assistant", "second")
    memory.add("user", "third")

    messages = memory.get_messages()
    assert len(messages) == 2
    assert messages[0]["content"] == "second"
    assert messages[1]["content"] == "third"


def test_conversation_memory_rejects_invalid_role():
    memory = ConversationMemory()

    try:
        memory.add("system", "not allowed")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")


def test_context_manager_limits_characters():
    context = ContextManager(max_messages=20, max_characters=20)
    context.add_user_message("x" * 30)
    context.add_assistant_message("y")

    result = context.build_context()
    assert len(result) <= 20


def test_long_term_memory_search():
    memory = LongTermMemory()
    memory.remember("The project uses Python and FastAPI", source="documentation")
    memory.remember("The database is SQLite", source="configuration")

    matches = memory.search("Python FastAPI")

    assert matches
    assert "Python" in matches[0]["content"]


def test_memory_manager_round_trip():
    manager = MemoryManager()

    manager.add_turn("Hello", "Welcome")
    manager.remember("The preferred language is Python")

    assert "Hello" in manager.build_context()
    assert "Python" in manager.retrieve_long_term("Python")[0]["content"]
