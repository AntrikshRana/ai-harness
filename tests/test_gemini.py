from app.models.gemini import GeminiModel


def test_gemini_adapter_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    model = GeminiModel()

    assert model.name == "gemini"
    assert model.is_available() is False


def test_gemini_generate_without_key_has_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    model = GeminiModel()

    try:
        model.generate("hello")
    except RuntimeError as exc:
        assert "GEMINI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError")
