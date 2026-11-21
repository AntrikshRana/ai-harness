from app.models.gpt import GPTModel
from app.models.qwen import QwenModel


def test_gpt_adapter_requires_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    model = GPTModel()

    assert model.name == "gpt"
    assert model.is_available() is False


def test_gpt_generate_without_key_has_clear_error(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    model = GPTModel()

    try:
        model.generate("hello")
    except RuntimeError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError")


def test_qwen_adapter_supports_dashscope_key(monkeypatch):
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    model = QwenModel()

    assert model.name == "qwen"
    assert model.is_available() is False


def test_qwen_generate_without_key_has_clear_error(monkeypatch):
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    model = QwenModel()

    try:
        model.generate("hello")
    except RuntimeError as exc:
        assert "DASHSCOPE_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError")
