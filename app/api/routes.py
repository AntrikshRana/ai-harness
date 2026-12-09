from fastapi import APIRouter, HTTPException, Request

from app.harness.memory_manager import MemoryManager

from .schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    ModelsResponse,
    ModelStatus,
    RAGIngestRequest,
    RAGIngestResponse,
    RAGSearchRequest,
    RAGSearchResponse,
    RAGSearchResult,
    ToolsResponse,
    ToolStatus,
    CalculatorRequest,
    DatabaseRequest,
    VisualizationRequest,
    MemoryRememberRequest,
    MemorySearchRequest,
    RoutingDecision,
    TaskPlanResponse,
    TaskRequest,
    TaskResponse,
    EvaluationRequest,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok")


@router.get("/routing")
def routing(request: Request):
    router_service = request.app.state.model_router
    return {
        "latest": router_service.last_decision,
        "history": router_service.get_routing_history(),
    }


@router.get("/models", response_model=ModelsResponse)
def models(request: Request):
    registry = request.app.state.registry
    statuses = [
        ModelStatus(name=name, available=model.is_available())
        for name, model in sorted(registry.registry.items())
    ]
    return ModelsResponse(models=statuses)


@router.post("/tasks", response_model=TaskResponse)
def classify_task(payload: TaskRequest, request: Request):
    task_type = request.app.state.planner.plan(payload.prompt)
    return TaskResponse(task_type=task_type)


@router.post("/tasks/plan", response_model=TaskPlanResponse)
def create_task_plan(payload: TaskRequest, request: Request):
    return request.app.state.planner.create_plan(payload.prompt).to_dict()


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request):
    orchestrator = request.app.state.orchestrator
    memory_managers = request.app.state.memory_managers
    memory_manager = memory_managers.get(payload.session_id)
    if memory_manager is None:
        memory_manager = MemoryManager()
        memory_managers[payload.session_id] = memory_manager
    orchestrator.memory_manager = memory_manager
    try:
        response = orchestrator.run(payload.prompt)
    except (KeyError, RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    memory_manager.add_turn(payload.prompt, response)

    return ChatResponse(
        status="success",
        task_type=orchestrator.last_task if hasattr(orchestrator, "last_task") else None,
        model=orchestrator.last_model if hasattr(orchestrator, "last_model") else None,
        tools=orchestrator.last_tools if hasattr(orchestrator, "last_tools") else [],
        task_results=getattr(orchestrator, "last_task_results", []),
        routing=(
            RoutingDecision(**request.app.state.model_router.last_decision)
            if getattr(request.app.state.model_router, "last_decision", None)
            else None
        ),
        response=response,
    )


@router.post("/rag/ingest", response_model=RAGIngestResponse)
def rag_ingest(payload: RAGIngestRequest, request: Request):
    chunks = request.app.state.retriever.ingest_text(
        payload.text,
        source=payload.source,
    )
    return RAGIngestResponse(chunks_ingested=chunks)


@router.post("/rag/search", response_model=RAGSearchResponse)
def rag_search(payload: RAGSearchRequest, request: Request):
    matches = request.app.state.retriever.retrieve(
        payload.query,
        top_k=payload.top_k,
    )
    return RAGSearchResponse(
        matches=[RAGSearchResult(**match) for match in matches]
    )


@router.get("/tools", response_model=ToolsResponse)
def tools(request: Request):
    client = request.app.state.mcp_client
    statuses = []
    for name in client.registry.list_tools():
        tool = client.registry.get(name)
        statuses.append(
            ToolStatus(
                name=name,
                description=getattr(tool, "description", ""),
            )
        )
    return ToolsResponse(tools=statuses)


@router.post("/tools/calculator")
def calculator(payload: CalculatorRequest, request: Request):
    return request.app.state.mcp_client.execute(
        "calculator",
        expression=payload.expression,
    )


@router.post("/tools/database")
def database(payload: DatabaseRequest, request: Request):
    return request.app.state.mcp_client.execute(
        "database",
        query=payload.query,
    )


@router.post("/tools/visualization")
def visualization(payload: VisualizationRequest, request: Request):
    return request.app.state.mcp_client.execute(
        "visualization",
        values=payload.values,
        title=payload.title,
    )


@router.post("/memory/remember")
def remember(payload: MemoryRememberRequest, request: Request):
    memory_managers = request.app.state.memory_managers
    memory_manager = memory_managers.get(payload.session_id)
    if memory_manager is None:
        memory_manager = MemoryManager()
        memory_managers[payload.session_id] = memory_manager
    entry = memory_manager.remember(payload.content, source=payload.source)
    return {"status": "stored", "entry": entry}


@router.post("/memory/search")
def search_memory(payload: MemorySearchRequest, request: Request):
    memory_managers = request.app.state.memory_managers
    memory_manager = memory_managers.get(payload.session_id)
    if memory_manager is None:
        return {"matches": []}
    return {
        "matches": memory_manager.retrieve_long_term(
            payload.query,
            limit=payload.limit,
        )
    }


@router.get("/memory/{session_id}")
def get_memory(session_id: str, request: Request):
    memory_manager = request.app.state.memory_managers.get(session_id)
    if memory_manager is None:
        return {"messages": [], "context": ""}
    return {
        "messages": memory_manager.context.conversation.get_messages(),
        "context": memory_manager.build_context(),
    }


@router.post("/evaluation/run")
def run_evaluation(payload: EvaluationRequest, request: Request):
    evaluator = request.app.state.evaluator
    if payload.approach == "single":
        return evaluator.evaluate_model(payload.model)
    if payload.approach == "multi-model":
        return evaluator.evaluate_multi_model()
    if payload.approach == "adaptive-harness":
        if evaluator.orchestrator is None:
            return {
                "approach": "adaptive-harness",
                "results": [],
                "summary": {
                    "case_count": 0,
                    "success_rate": 0.0,
                    "average_quality": 0.0,
                    "average_latency_seconds": 0.0,
                    "estimated_cost": 0.0,
                    "failure_count": 0,
                },
            }
        return evaluator.evaluate_harness()
    return evaluator.benchmark()