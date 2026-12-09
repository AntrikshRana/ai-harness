from app.evaluation.evaluator import Evaluator
from app.evaluation.metrics import (
    aggregate_metrics,
    calculate_quality,
    estimate_cost,
)
from app.evaluation.test_cases import get_evaluation_cases
from app.models.model_registry import ModelRegistry


class FakeAvailableModel:
    name = "gemini"

    def is_available(self):
        return True

    def generate(self, prompt):
        return "The sky blue and light scattering explain this."


class FakeUnavailableModel:
    name = "gpt"

    def is_available(self):
        return False

    def generate(self, prompt):
        return ""


def test_evaluation_cases_are_representative():
    cases = get_evaluation_cases()

    assert len(cases) >= 4
    assert {case["task_type"] for case in cases} == {
        "coding",
        "reasoning",
        "data_analysis",
        "general",
    }


def test_quality_metric_matches_terms():
    quality = calculate_quality(
        "A Python function uses def and sum.",
        ["python", "def", "sum"],
    )

    assert quality == 1.0


def test_aggregate_metrics_handles_empty_results():
    summary = aggregate_metrics([])

    assert summary["case_count"] == 0
    assert summary["success_rate"] == 0.0


def test_estimated_cost_is_positive():
    assert estimate_cost("gemini") > 0


def test_evaluator_single_model_success():
    registry = ModelRegistry()
    registry.add("gemini", FakeAvailableModel())
    evaluator = Evaluator(registry=registry)

    report = evaluator.evaluate_model("gemini")

    assert report["approach"] == "single:gemini"
    assert report["summary"]["case_count"] == 4
    assert report["summary"]["success_rate"] == 1.0


def test_evaluator_reports_unavailable_model():
    registry = ModelRegistry()
    registry.add("gpt", FakeUnavailableModel())
    evaluator = Evaluator(registry=registry)

    report = evaluator.evaluate_model("gpt")

    assert report["summary"]["success_rate"] == 0.0
    assert report["summary"]["failure_count"] == 4


def test_harness_evaluation_counts_cost_for_each_executed_task():
    class FakeHarnessOrchestrator:
        last_model = "gemini"
        last_task_results = [
            {"model": "qwen"},
            {"model": "gemini"},
        ]

        def run(self, prompt):
            return "The sales trend increased."

    evaluator = Evaluator(orchestrator=FakeHarnessOrchestrator())
    report = evaluator.evaluate_harness([{
        "id": "case-1",
        "task_type": "data_analysis",
        "prompt": "Analyze sales",
        "expected_terms": ["sales"],
    }])

    result = report["results"][0]
    assert result["model"] == "qwen,gemini"
    assert result["estimated_cost"] == round(
        estimate_cost("qwen") + estimate_cost("gemini"),
        6,
    )
