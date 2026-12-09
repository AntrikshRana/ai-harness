from typing import Optional

from pydantic import BaseModel, Field


class RoutingDecision(BaseModel):
    task_type: str
    complexity: str
    selected_model: str
    score: float
    fallback_models: list[str]
    reason: str


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, description="User request for the harness")
    session_id: str = Field(default="default", min_length=1)


class ValidationResponse(BaseModel):
    valid: bool
    errors: list[str]
    checks: list[str]


class TaskExecutionResponse(BaseModel):
    id: str
    description: str
    task_type: str
    depends_on: list[str]
    model: str
    response: str
    validation: Optional[ValidationResponse] = None


class ChatResponse(BaseModel):
    status: str
    task_type: Optional[str] = None
    model: Optional[str] = None
    tools: list[str] = Field(default_factory=list)
    task_results: list[TaskExecutionResponse] = Field(default_factory=list)
    routing: Optional[RoutingDecision] = None
    response: str


class TaskRequest(BaseModel):
    prompt: str = Field(min_length=1, description="Natural-language request")


class TaskResponse(BaseModel):
    task_type: str


class PlannedTaskResponse(BaseModel):
    id: str
    description: str
    task_type: str
    depends_on: list[str]


class TaskPlanResponse(BaseModel):
    objective: str
    tasks: list[PlannedTaskResponse]
    source: str


class ModelStatus(BaseModel):
    name: str
    available: bool


class ModelsResponse(BaseModel):
    models: list[ModelStatus]


class HealthResponse(BaseModel):
    status: str


class RAGIngestRequest(BaseModel):
    text: str = Field(min_length=1)
    source: str = "inline"


class RAGIngestResponse(BaseModel):
    chunks_ingested: int


class RAGSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=20)


class RAGSearchResult(BaseModel):
    text: str
    source: str
    chunk_index: int
    score: float


class RAGSearchResponse(BaseModel):
    matches: list[RAGSearchResult]


class ToolStatus(BaseModel):
    name: str
    description: str


class ToolsResponse(BaseModel):
    tools: list[ToolStatus]


class CalculatorRequest(BaseModel):
    expression: str = Field(min_length=1)


class DatabaseRequest(BaseModel):
    query: str = Field(min_length=1)


class VisualizationRequest(BaseModel):
    values: list[float] | dict[str, float]
    title: str = "Chart"


class MemoryRememberRequest(BaseModel):
    session_id: str = "default"
    content: str = Field(min_length=1)
    source: str = "conversation"


class MemorySearchRequest(BaseModel):
    session_id: str = "default"
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)


class EvaluationRequest(BaseModel):
    approach: str = Field(
        default="all",
        pattern="^(all|single|multi-model|adaptive-harness)$",
    )
    model: str = Field(default="gemini")

