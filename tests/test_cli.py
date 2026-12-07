from app import cli


class FakeMemoryManager:
    def __init__(self):
        self.turns = []

    def add_turn(self, prompt, response):
        self.turns.append((prompt, response))


class FakeOrchestrator:
    def __init__(self, response):
        self.response = response
        self.last_task = "reasoning"
        self.last_model = "gemini"
        self.memory_manager = None

    def run(self, prompt):
        return self.response


def test_cli_sends_single_prompt_and_saves_turn(monkeypatch, capsys):
    memory_manager = FakeMemoryManager()
    orchestrator = FakeOrchestrator("A clear answer.")
    monkeypatch.setattr(
        cli.app.state,
        "memory_managers",
        {"cli-test": memory_manager},
    )
    monkeypatch.setattr(cli.app.state, "orchestrator", orchestrator)

    result = cli.main(["--session-id", "cli-test", "Explain gravity"])

    output = capsys.readouterr().out
    assert result == 0
    assert "[reasoning -> gemini]" in output
    assert "A clear answer." in output
    assert memory_manager.turns == [("Explain gravity", "A clear answer.")]
    assert orchestrator.memory_manager is memory_manager


def test_cli_reports_orchestration_error(monkeypatch, capsys):
    class FailedOrchestrator(FakeOrchestrator):
        def run(self, prompt):
            raise RuntimeError("No model available")

    monkeypatch.setattr(
        cli.app.state,
        "memory_managers",
        {"default": FakeMemoryManager()},
    )
    monkeypatch.setattr(
        cli.app.state,
        "orchestrator",
        FailedOrchestrator(""),
    )

    result = cli.main(["Explain gravity"])

    captured = capsys.readouterr()
    assert result == 1
    assert "Harness error: No model available" in captured.err


def test_cli_interactive_session_exits_and_remembers_turn(monkeypatch, capsys):
    memory_manager = FakeMemoryManager()
    orchestrator = FakeOrchestrator("A clear answer.")
    monkeypatch.setattr(
        cli.app.state,
        "memory_managers",
        {"default": memory_manager},
    )
    monkeypatch.setattr(cli.app.state, "orchestrator", orchestrator)
    prompts = iter(["Explain gravity", "/quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(prompts))

    result = cli.main([])

    output = capsys.readouterr().out
    assert result == 0
    assert "Adaptive Multi-LLM Harness" in output
    assert "A clear answer." in output
    assert memory_manager.turns == [("Explain gravity", "A clear answer.")]
