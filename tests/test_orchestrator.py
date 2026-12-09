from app.harness.orchestrator import Orchestrator
from app.harness.task_planner import PlannedTask, TaskPlan
from app.harness.validator import Validator

class FakeModel():
    def __init__(self,response,name,available):
        self.response = response
        self.name = name
        self.available = available
    
    def generate(self,prompt):
        return self.response
    
    def is_available(self):
        return self.available
    
class FakeTaskPlanner():
    def plan(self,prompt):
        return "coding"
    
class FakeModelRouter():
    
    def __init__(self,fake_gemini,fake_gpt):
        self.fake_gemini = fake_gemini
        self.fake_gpt = fake_gpt
    
    def route(self,task_type,already_tried):
        if "gemini" in already_tried:
            return self.fake_gpt
        return self.fake_gemini

class FakeValidator:
    def validate(self,response):
        if response == "Good":
            return True
        return False

def test_orchestrator():
    fake_gemini = FakeModel("Bad","gemini",True)
    fake_gpt = FakeModel("Good","gpt",True)
    
    fake_router = FakeModelRouter(fake_gemini,fake_gpt)
    
    fake_planner = FakeTaskPlanner()
    
    fake_validator = FakeValidator()
    
    orchestrator = Orchestrator(fake_planner,fake_router,fake_validator)
    
    response = orchestrator.run("Test prompt")
    
    assert response == "Good"


class StructuredPlanner:
    def __init__(self, tasks):
        self.tasks = tasks

    def create_plan(self, prompt):
        return TaskPlan(
            objective=prompt,
            tasks=tuple(self.tasks),
            source="test",
        )


class RecordingModel:
    def __init__(self, name, response):
        self.name = name
        self.response = response
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        return self.response


class RecordingRouter:
    def __init__(self, models):
        self.models = models
        self.calls = []

    def route(self, task_type, already_tried, prompt=""):
        self.calls.append((task_type, prompt))
        return self.models[task_type]


class NonEmptyValidator:
    def validate(self, response):
        return bool(response and response.strip())


def test_orchestrator_runs_dependencies_first_and_passes_results():
    analysis_model = RecordingModel("qwen", "Analysis result")
    coding_model = RecordingModel("gpt", "Code result")
    reasoning_model = RecordingModel("gemini", "Explanation result")
    router = RecordingRouter({
        "data_analysis": analysis_model,
        "coding": coding_model,
        "reasoning": reasoning_model,
    })
    planner = StructuredPlanner([
        PlannedTask(
            id="explain",
            description="Explain the findings",
            task_type="reasoning",
            depends_on=("analyze",),
        ),
        PlannedTask(
            id="analyze",
            description="Analyze the dataset",
            task_type="data_analysis",
        ),
        PlannedTask(
            id="implement",
            description="Write a small parser",
            task_type="coding",
        ),
    ])
    orchestrator = Orchestrator(planner, router, NonEmptyValidator())

    response = orchestrator.run("Analyze the dataset, explain findings, and write a parser")

    assert [task_type for task_type, _ in router.calls] == [
        "data_analysis",
        "coding",
        "reasoning",
    ]
    assert "Analysis result" in reasoning_model.prompts[0]
    assert "prerequisite task results" not in coding_model.prompts[0]
    assert "### Analyze the dataset\nAnalysis result" in response
    assert "### Explain the findings\nExplanation result" in response
    assert [item["id"] for item in orchestrator.last_task_results] == [
        "analyze",
        "implement",
        "explain",
    ]


def test_orchestrator_stops_when_a_task_fails():
    failed_model = RecordingModel("qwen", "")
    later_model = RecordingModel("gemini", "Should not run")
    router = RecordingRouter({
        "data_analysis": failed_model,
        "reasoning": later_model,
    })
    planner = StructuredPlanner([
        PlannedTask(
            id="analyze",
            description="Analyze data",
            task_type="data_analysis",
        ),
        PlannedTask(
            id="explain",
            description="Explain the result",
            task_type="reasoning",
            depends_on=("analyze",),
        ),
    ])
    orchestrator = Orchestrator(
        planner,
        router,
        NonEmptyValidator(),
        max_retries=1,
    )

    try:
        orchestrator.run("Analyze data then explain the result")
    except RuntimeError as error:
        assert "task 'analyze'" in str(error)
    else:
        raise AssertionError("Expected failed task to stop the workflow")

    assert [task_type for task_type, _ in router.calls] == ["data_analysis"]
    assert later_model.prompts == []


def test_orchestrator_rejects_cyclic_dependencies():
    planner = StructuredPlanner([
        PlannedTask(
            id="first",
            description="First task",
            task_type="reasoning",
            depends_on=("second",),
        ),
        PlannedTask(
            id="second",
            description="Second task",
            task_type="reasoning",
            depends_on=("first",),
        ),
    ])
    orchestrator = Orchestrator(planner, RecordingRouter({}), NonEmptyValidator())

    try:
        orchestrator.run("Do two tasks")
    except ValueError as error:
        assert "cycle" in str(error)
    else:
        raise AssertionError("Expected cyclic dependencies to be rejected")


def test_orchestrator_retries_invalid_output_with_fallback_model():
    first_model = RecordingModel(
        "gemini",
        "You should solve it by iterating over the values.",
    )
    fallback_model = RecordingModel(
        "gpt",
        "```python\ndef sum_values(values):\n    return sum(values)\n```",
    )

    class FallbackRouter:
        def __init__(self):
            self.attempted = []

        def route(self, task_type, already_tried, prompt=""):
            self.attempted.append(tuple(already_tried))
            return fallback_model if already_tried else first_model

    router = FallbackRouter()
    planner = StructuredPlanner([
        PlannedTask(
            id="write-function",
            description="Write a Python function that sums values",
            task_type="coding",
        ),
    ])
    orchestrator = Orchestrator(
        planner,
        router,
        Validator(),
        max_retries=2,
    )

    response = orchestrator.run("Write a function to sum values")

    assert response == fallback_model.response
    assert router.attempted == [(), ("gemini",)]
    assert orchestrator.last_task_results[0]["model"] == "gpt"
    assert orchestrator.last_task_results[0]["validation"]["valid"] is True


def test_orchestrator_reports_validation_failure_when_no_fallback_exists():
    model = RecordingModel("gemini", "No code here.")

    class SingleModelRouter:
        def route(self, task_type, already_tried, prompt=""):
            if already_tried:
                raise RuntimeError("No model available")
            return model

    planner = StructuredPlanner([
        PlannedTask(
            id="write-function",
            description="Write a function that sums values",
            task_type="coding",
        ),
    ])
    orchestrator = Orchestrator(
        planner,
        SingleModelRouter(),
        Validator(),
        max_retries=2,
    )

    try:
        orchestrator.run("Write a function to sum values")
    except RuntimeError as error:
        assert "response failed validation" in str(error)
        assert "contains no code" in str(error)
        assert "No model available" in str(error)
    else:
        raise AssertionError("Expected validation failure to be reported")
