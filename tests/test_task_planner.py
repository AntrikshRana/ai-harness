from app.models.base_model import BaseModel
from app.harness.task_planner import TaskPlanner

import pytest

class FakeModel(BaseModel):
    
    def __init__(self,response):
        self.response = response
    
    def generate(self,prompt: str) ->str :
        return self.response
    
    def is_available(self) -> bool :
        return True
    

def test_task_planner():
    fake_gemini = FakeModel("coding")
    
    planner = TaskPlanner(fake_gemini)
    
    task = planner.plan("Code Dijkstra Algorithm")
    
    assert task == "coding","Task is not coding"
    
def test_invalid_task():
    fake_gemini = FakeModel("translation")
    
    planner = TaskPlanner(fake_gemini)
    
    
    with pytest.raises(ValueError):
        planner.plan("How's the weather today")
        
def test_task_planner_strips_response():
    fake_gemini = FakeModel("coding\n")
    
    planner = TaskPlanner(fake_gemini)
    
    response = planner.plan("Remove whiteapaces")
    
    assert response == "coding"
    
def test_task_planner_normalizes_response():
    fake_gemini = FakeModel("CODING")
    
    planner = TaskPlanner(fake_gemini)
    
    reponse = planner.plan("Uppercase return")
    
    assert reponse == "coding"


def test_create_plan_uses_structured_model_response():
    response = """
    {
      "objective": "Analyze sales and report findings",
      "tasks": [
        {
          "id": "analyze",
          "description": "Analyze sales data",
          "task_type": "data_analysis",
          "depends_on": []
        },
        {
          "id": "summarize",
          "description": "Explain the sales trend",
          "task_type": "reasoning",
          "depends_on": ["analyze"]
        }
      ]
    }
    """
    planner = TaskPlanner(FakeModel(response))

    plan = planner.create_plan("Analyze sales and explain the trend")

    assert plan.objective == "Analyze sales and report findings"
    assert [task.id for task in plan.tasks] == ["analyze", "summarize"]
    assert plan.tasks[1].depends_on == ("analyze",)
    assert plan.source == "model"


def test_create_plan_heuristically_decomposes_complex_prompt():
    class UnavailableModel(FakeModel):
        def is_available(self) -> bool:
            return False

    planner = TaskPlanner(UnavailableModel(""))

    plan = planner.create_plan(
        "Analyze the dataset, identify anomalies, explain the trend, "
        "and generate a plot"
    )

    assert len(plan.tasks) == 4
    assert [task.id for task in plan.tasks] == [
        "task_1",
        "task_2",
        "task_3",
        "task_4",
    ]
    assert [task.description for task in plan.tasks] == [
        "Analyze the dataset",
        "identify anomalies",
        "explain the trend",
        "generate a plot",
    ]
    assert all(task.task_type == "data_analysis" for task in plan.tasks)
    assert plan.source == "heuristic"


def test_create_plan_adds_dependencies_for_explicit_sequence():
    class UnavailableModel(FakeModel):
        def is_available(self) -> bool:
            return False

    planner = TaskPlanner(UnavailableModel(""))

    plan = planner.create_plan(
        "Analyze the data, then explain the trend"
    )

    assert plan.tasks[0].depends_on == ()
    assert plan.tasks[1].depends_on == ("task_1",)


def test_create_plan_falls_back_when_model_returns_cyclic_dependencies():
    response = """
    {
      "objective": "Complete two dependent tasks",
      "tasks": [
        {
          "id": "first",
          "description": "First task",
          "task_type": "reasoning",
          "depends_on": ["second"]
        },
        {
          "id": "second",
          "description": "Second task",
          "task_type": "coding",
          "depends_on": ["first"]
        }
      ]
    }
    """
    planner = TaskPlanner(FakeModel(response))

    plan = planner.create_plan("Do two tasks")

    assert len(plan.tasks) == 1
    assert plan.source == "heuristic"
    