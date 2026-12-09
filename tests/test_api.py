from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_task_endpoint_uses_heuristic_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.post("/tasks", json={"prompt": "Write a Python function"})

    assert response.status_code == 200
    assert response.json() == {"task_type": "coding"}


def test_task_plan_endpoint_returns_structured_plan(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.post(
        "/tasks/plan",
        json={
            "prompt": "Analyze the dataset, then explain the trend",
        },
    )

    assert response.status_code == 200
    plan = response.json()
    assert plan["objective"] == "Analyze the dataset, then explain the trend"
    assert plan["source"] == "heuristic"
    assert len(plan["tasks"]) == 2
    assert plan["tasks"][1]["depends_on"] == ["task_1"]


def test_models_endpoint_reports_adapters(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.get("/models")

    assert response.status_code == 200
    names = {model["name"] for model in response.json()["models"]}
    assert names == {"gemini", "gpt", "qwen"}


def test_chat_endpoint_returns_clear_service_unavailable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.post("/chat", json={"prompt": "Explain why the sky is blue"})

    assert response.status_code == 503
    assert "No model available" in response.json()["detail"]


def test_chat_endpoint_includes_per_task_results():
    app = create_app()

    class CompletedOrchestrator:
        last_task = "multi_task"
        last_model = "gemini"
        last_tools = []
        last_task_results = [{
            "id": "task_1",
            "description": "Explain the result",
            "task_type": "reasoning",
            "depends_on": [],
            "model": "gemini",
            "response": "The result is clear.",
            "validation": {
                "valid": True,
                "errors": [],
                "checks": ["response_type", "non_empty"],
            },
        }]

        def run(self, prompt):
            return "The result is clear."

    app.state.orchestrator = CompletedOrchestrator()
    client = TestClient(app)

    response = client.post(
        "/chat",
        json={"prompt": "Explain the result"},
    )

    assert response.status_code == 200
    assert response.json()["task_results"][0]["model"] == "gemini"
    assert response.json()["task_results"][0]["response"] == "The result is clear."
    assert response.json()["task_results"][0]["validation"]["valid"] is True


def test_rag_ingest_and_search_endpoints():
    client = TestClient(create_app())

    ingest = client.post(
        "/rag/ingest",
        json={
            "text": "The harness routes Python coding requests to GPT.",
            "source": "test-notes.md",
        },
    )
    search = client.post(
        "/rag/search",
        json={"query": "Python coding routing", "top_k": 1},
    )

    assert ingest.status_code == 200
    assert ingest.json()["chunks_ingested"] == 1
    assert search.status_code == 200
    assert search.json()["matches"][0]["source"] == "test-notes.md"


def test_tool_endpoints(monkeypatch):
    client = TestClient(create_app())

    tools = client.get("/tools")
    calculator = client.post(
        "/tools/calculator",
        json={"expression": "7 * 6"},
    )

    assert tools.status_code == 200
    assert {tool["name"] for tool in tools.json()["tools"]} == {
        "calculator",
        "database",
        "visualization",
    }
    assert calculator.status_code == 200
    assert calculator.json()["result"] == 42


def test_memory_api_round_trip():
    client = TestClient(create_app())

    remember = client.post(
        "/memory/remember",
        json={
            "session_id": "test-session",
            "content": "The user's preferred language is Python",
            "source": "preferences",
        },
    )
    search = client.post(
        "/memory/search",
        json={
            "session_id": "test-session",
            "query": "Python",
        },
    )
    history = client.get("/memory/test-session")

    assert remember.status_code == 200
    assert remember.json()["status"] == "stored"
    assert search.status_code == 200
    assert "Python" in search.json()["matches"][0]["content"]
    assert history.status_code == 200


def test_routing_endpoint():
    client = TestClient(create_app())

    response = client.get("/routing")

    assert response.status_code == 200
    assert "latest" in response.json()
    assert "history" in response.json()


def test_evaluation_endpoint(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.post(
        "/evaluation/run",
        json={"approach": "single", "model": "gemini"},
    )

    assert response.status_code == 200
    assert response.json()["summary"]["case_count"] == 4
    assert response.json()["summary"]["failure_count"] == 4
