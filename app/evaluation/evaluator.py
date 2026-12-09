import time

from app.evaluation.metrics import (
    aggregate_metrics,
    calculate_latency,
    calculate_quality,
    estimate_cost,
)
from app.evaluation.test_cases import get_evaluation_cases


class Evaluator:
    def __init__(self, registry=None, orchestrator=None, planner=None):
        self.registry = registry
        self.orchestrator = orchestrator
        self.planner = planner

    def evaluate_model(self, model_name: str, cases: list[dict] | None = None) -> dict:
        cases = cases or get_evaluation_cases()
        results = []

        if self.registry is None:
            raise ValueError("A model registry is required")

        try:
            model = self.registry.get(model_name)
        except KeyError:
            model = None

        for case in cases:
            start = time.perf_counter()
            answer = ""
            success = False
            error = None
            if model is not None and model.is_available():
                try:
                    answer = model.generate(case["prompt"])
                    success = bool(answer and answer.strip())
                except Exception as exc:
                    error = str(exc)
            else:
                error = f"Model '{model_name}' is unavailable"
            end = time.perf_counter()

            results.append({
                "case_id": case["id"],
                "task_type": case["task_type"],
                "model": model_name,
                "answer": answer,
                "quality": calculate_quality(answer, case["expected_terms"]),
                "latency_seconds": calculate_latency(start, end),
                "estimated_cost": estimate_cost(model_name),
                "success": success,
                "error": error,
            })

        return {
            "approach": f"single:{model_name}",
            "results": results,
            "summary": aggregate_metrics(results),
        }

    def evaluate_multi_model(self, cases: list[dict] | None = None) -> dict:
        cases = cases or get_evaluation_cases()
        results = []

        for case in cases:
            start = time.perf_counter()
            answers = []
            used_models = []
            errors = []
            for model_name in ("gemini", "gpt", "qwen"):
                try:
                    model = self.registry.get(model_name)
                except KeyError:
                    continue
                if not model.is_available():
                    continue
                try:
                    answer = model.generate(case["prompt"])
                    if answer and answer.strip():
                        answers.append(answer)
                        used_models.append(model_name)
                except Exception as exc:
                    errors.append(f"{model_name}: {exc}")
            end = time.perf_counter()

            combined = "\n\n".join(answers)
            success = bool(combined)
            results.append({
                "case_id": case["id"],
                "task_type": case["task_type"],
                "model": ",".join(used_models) or "none",
                "answer": combined,
                "quality": calculate_quality(combined, case["expected_terms"]),
                "latency_seconds": calculate_latency(start, end),
                "estimated_cost": round(
                    sum(estimate_cost(name) for name in used_models),
                    6,
                ),
                "success": success,
                "error": "; ".join(errors) if errors else None,
            })

        return {
            "approach": "multi-model",
            "results": results,
            "summary": aggregate_metrics(results),
        }

    def evaluate_harness(self, cases: list[dict] | None = None) -> dict:
        cases = cases or get_evaluation_cases()
        results = []

        for case in cases:
            start = time.perf_counter()
            answer = ""
            error = None
            try:
                answer = self.orchestrator.run(case["prompt"])
                success = bool(answer and answer.strip())
            except Exception as exc:
                success = False
                error = str(exc)
            end = time.perf_counter()

            model_name = getattr(self.orchestrator, "last_model", "") or "none"
            task_results = getattr(self.orchestrator, "last_task_results", [])
            task_models = [
                result["model"]
                for result in task_results
                if result.get("model")
            ]
            evaluated_models = task_models or (
                [model_name] if model_name != "none" else []
            )
            results.append({
                "case_id": case["id"],
                "task_type": case["task_type"],
                "model": ",".join(evaluated_models) or "none",
                "answer": answer,
                "quality": calculate_quality(answer, case["expected_terms"]),
                "latency_seconds": calculate_latency(start, end),
                "estimated_cost": round(
                    sum(estimate_cost(name) for name in evaluated_models),
                    6,
                ),
                "success": success,
                "error": error,
            })

        return {
            "approach": "adaptive-harness",
            "results": results,
            "summary": aggregate_metrics(results),
        }

    def benchmark(self) -> dict:
        approaches = []
        for model_name in ("gemini", "gpt", "qwen"):
            if self.registry is not None:
                approaches.append(self.evaluate_model(model_name))
        approaches.append(self.evaluate_multi_model())
        if self.orchestrator is not None:
            approaches.append(self.evaluate_harness())
        return {
            "approaches": approaches,
            "test_cases": len(get_evaluation_cases()),
        }