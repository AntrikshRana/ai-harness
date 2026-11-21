from fastapi import FastAPI

from app.api.routes import router
from app.harness.model_router import ModelRouter
from app.harness.orchestrator import Orchestrator
from app.harness.task_planner import TaskPlanner
from app.harness.validator import Validator
from app.models.gemini import GeminiModel
from app.models.gpt import GPTModel
from app.models.model_registry import ModelRegistry
from app.models.qwen import QwenModel
from app.rag.retriever import Retriever
from app.mcp.client import MCPClient
from app.harness.memory_manager import MemoryManager
from app.evaluation.evaluator import Evaluator


def create_app() -> FastAPI:
    app = FastAPI(
        title="Adaptive Multi-LLM Harness",
        version="0.1.0",
    )

    registry = ModelRegistry()
    registry.add("gemini", GeminiModel())
    registry.add("gpt", GPTModel())
    registry.add("qwen", QwenModel())

    planner = TaskPlanner(registry.get("gemini"))
    model_router = ModelRouter(registry)
    validator = Validator()
    retriever = Retriever()
    retriever.ingest_directory("data/raw")
    retriever.ingest_directory("data/sample")
    mcp_client = MCPClient()
    memory_managers: dict[str, MemoryManager] = {
        "default": MemoryManager(),
    }
    orchestrator = Orchestrator(
        planner,
        model_router,
        validator,
        retriever=retriever,
        mcp_client=mcp_client,
        memory_manager=memory_managers["default"],
    )

    app.state.registry = registry
    app.state.planner = planner
    app.state.model_router = model_router
    app.state.validator = validator
    app.state.retriever = retriever
    app.state.mcp_client = mcp_client
    app.state.memory_managers = memory_managers
    app.state.evaluator = Evaluator(
        registry=registry,
        orchestrator=orchestrator,
        planner=planner,
    )
    app.state.orchestrator = orchestrator
    app.include_router(router)
    return app


app = create_app()