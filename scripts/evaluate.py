import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.evaluation.evaluator import Evaluator
from app.models.gemini import GeminiModel
from app.models.gpt import GPTModel
from app.models.model_registry import ModelRegistry
from app.models.qwen import QwenModel


def main():
    registry = ModelRegistry()
    registry.add("gemini", GeminiModel())
    registry.add("gpt", GPTModel())
    registry.add("qwen", QwenModel())

    evaluator = Evaluator(registry=registry)
    report = evaluator.benchmark()
    for approach in report["approaches"]:
        summary = approach["summary"]
        print(f"{approach['approach']}: {summary}")


if __name__ == "__main__":
    main()