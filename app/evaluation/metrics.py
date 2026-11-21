from typing import Iterable


MODEL_COST_PER_REQUEST = {
    "gemini": 0.0002,
    "gpt": 0.0015,
    "qwen": 0.0006,
}


def calculate_quality(answer: str, expected_terms: Iterable[str]) -> float:
    if not answer:
        return 0.0
    normalized = answer.lower()
    terms = [term.lower() for term in expected_terms]
    if not terms:
        return 1.0
    matches = sum(term in normalized for term in terms)
    return round(matches / len(terms), 4)


def calculate_latency(start_seconds: float, end_seconds: float) -> float:
    return max(0.0, round(end_seconds - start_seconds, 6))


def estimate_cost(model_name: str) -> float:
    return MODEL_COST_PER_REQUEST.get(model_name, 0.001)


def aggregate_metrics(results: list[dict]) -> dict:
    if not results:
        return {
            "case_count": 0,
            "success_rate": 0.0,
            "average_quality": 0.0,
            "average_latency_seconds": 0.0,
            "estimated_cost": 0.0,
            "failure_count": 0,
        }

    success_count = sum(bool(result["success"]) for result in results)
    return {
        "case_count": len(results),
        "success_rate": round(success_count / len(results), 4),
        "average_quality": round(
            sum(float(result["quality"]) for result in results) / len(results),
            4,
        ),
        "average_latency_seconds": round(
            sum(float(result["latency_seconds"]) for result in results) / len(results),
            6,
        ),
        "estimated_cost": round(
            sum(float(result["estimated_cost"]) for result in results),
            6,
        ),
        "failure_count": len(results) - success_count,
    }