import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.evaluation.evaluator import Evaluator
from app.harness.memory_manager import MemoryManager
from app.harness.model_router import ModelRouter
from app.harness.orchestrator import Orchestrator
from app.harness.task_planner import TaskPlanner
from app.harness.validator import Validator
from app.models.gemini import GeminiModel
from app.models.gpt import GPTModel
from app.models.model_registry import ModelRegistry
from app.models.qwen import QwenModel


def main():
    registry = ModelRegistry()
    registry.add("gemini", GeminiModel())
    registry.add("gpt", GPTModel())
    registry.add("qwen", QwenModel())

    planner = TaskPlanner(registry.get("gemini"))
    router = ModelRouter(registry)
    orchestrator = Orchestrator(
        planner,
        router,
        Validator(),
        memory_manager=MemoryManager(),
    )

    evaluator = Evaluator(
        registry=registry,
        orchestrator=orchestrator,
        planner=planner,
    )
    print(json.dumps(evaluator.benchmark(), indent=2))


if __name__ == "__main__":
    main()