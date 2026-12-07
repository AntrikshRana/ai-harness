import json
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PlannedTask:
    id: str
    description: str
    task_type: str
    depends_on: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "task_type": self.task_type,
            "depends_on": list(self.depends_on),
        }


@dataclass(frozen=True)
class TaskPlan:
    objective: str
    tasks: tuple[PlannedTask, ...]
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "tasks": [task.to_dict() for task in self.tasks],
            "source": self.source,
        }


class TaskPlanner:
    task_types = ("coding", "reasoning", "data_analysis", "general")
    action_pattern = re.compile(
        r"\b(?:analy[sz]e|identify|explain|generate|create|compare|calculate|"
        r"compute|plot|visuali[sz]e|summari[sz]e|write|build|implement|debug|"
        r"review|list|find|extract|transform|convert|test|deploy)\b",
        re.IGNORECASE,
    )

    def __init__(self, model):
        self.model = model

    def plan(self, prompt):
        """Classify a request, retained for the existing /tasks API."""
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")
        if getattr(self.model, "is_available", lambda: True)():
            try:
                return self._plan_with_model(prompt)
            except ValueError:
                raise
            except Exception:
                pass
        return self._plan_heuristically(prompt)

    def create_plan(self, prompt: str) -> TaskPlan:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        if getattr(self.model, "is_available", lambda: True)():
            try:
                return self._create_plan_with_model(prompt)
            except (ValueError, TypeError):
                return self._create_plan_heuristically(prompt)

        return self._create_plan_heuristically(prompt)

    def _plan_with_model(self, prompt):
        instruction = f"""
        Classify the following user request into exactly one of:
        reasoning, coding, data_analysis, general.

        Return only task type.

        {prompt}
        """
        response = self.model.generate(instruction).strip().lower()

        if response in self.task_types:
            return response
        raise ValueError(f"Invalid task type: {response}")

    def _create_plan_with_model(self, prompt: str) -> TaskPlan:
        instruction = f"""
        Decompose the user's request into an ordered plan with one or more
        actionable tasks. Use only these task types: reasoning, coding,
        data_analysis, general. Dependencies must refer to task IDs.
        Return only valid JSON with this shape:
        {{
          "objective": "short statement of the user's main goal",
          "tasks": [
            {{
              "id": "task_1",
              "description": "one actionable task",
              "task_type": "reasoning",
              "depends_on": []
            }}
          ]
        }}

        User request:
        {prompt}
        """
        response = self.model.generate(instruction).strip()
        if response.startswith("```"):
            response = re.sub(r"^```(?:json)?\s*|\s*```$", "", response)
        data = json.loads(response)
        return self._validated_plan(data)

    def _validated_plan(self, data: Any, source: str = "model") -> TaskPlan:
        if not isinstance(data, dict):
            raise ValueError("Plan must be a JSON object")
        objective = data.get("objective")
        raw_tasks = data.get("tasks")
        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Plan objective must be a non-empty string")
        if not isinstance(raw_tasks, list) or not raw_tasks:
            raise ValueError("Plan must contain at least one task")

        tasks = []
        seen_ids = set()
        for item in raw_tasks:
            if not isinstance(item, dict):
                raise ValueError("Each planned task must be an object")
            task_id = item.get("id")
            description = item.get("description")
            task_type = item.get("task_type")
            dependencies = item.get("depends_on", [])
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("Each planned task needs a non-empty ID")
            if task_id in seen_ids:
                raise ValueError(f"Duplicate task ID: {task_id}")
            if not isinstance(description, str) or not description.strip():
                raise ValueError(f"Task '{task_id}' needs a description")
            if task_type not in self.task_types:
                raise ValueError(f"Unknown task type for '{task_id}': {task_type}")
            if not isinstance(dependencies, list) or not all(
                isinstance(dependency, str) and dependency
                for dependency in dependencies
            ):
                raise ValueError(f"Invalid dependencies for task '{task_id}'")
            if len(set(dependencies)) != len(dependencies):
                raise ValueError(f"Duplicate dependencies for task '{task_id}'")
            tasks.append(
                PlannedTask(
                    id=task_id,
                    description=description.strip(),
                    task_type=task_type,
                    depends_on=tuple(dependencies),
                )
            )
            seen_ids.add(task_id)

        task_ids = {task.id for task in tasks}
        for task in tasks:
            if task.id in task.depends_on:
                raise ValueError(f"Task '{task.id}' cannot depend on itself")
            unknown = set(task.depends_on) - task_ids
            if unknown:
                raise ValueError(
                    f"Task '{task.id}' depends on unknown task(s): "
                    f"{', '.join(sorted(unknown))}"
                )

        self._validate_acyclic(tasks)
        return TaskPlan(
            objective=objective.strip(),
            tasks=tuple(tasks),
            source=source,
        )

    @staticmethod
    def _validate_acyclic(tasks: list[PlannedTask]) -> None:
        dependencies = {task.id: task.depends_on for task in tasks}
        visiting = set()
        visited = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError("Task dependencies must not contain a cycle")
            if task_id in visited:
                return
            visiting.add(task_id)
            for dependency in dependencies[task_id]:
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in dependencies:
            visit(task_id)

    def _create_plan_heuristically(self, prompt: str) -> TaskPlan:
        actions = list(self.action_pattern.finditer(prompt))
        clauses = []
        if actions:
            boundaries = []
            previous = actions[0]
            for match in actions[1:]:
                separator = prompt[previous.end():match.start()]
                if re.search(
                    r"[,;]|\b(?:and|then|after that)\b",
                    separator,
                    re.IGNORECASE,
                ):
                    boundaries.append(match.start())
                previous = match
            start = 0
            for boundary in boundaries:
                clause = prompt[start:boundary].strip(" ,;:")
                clause = re.sub(
                    r"(?:,?\s+and|\s+then|\s+after that)\s*$",
                    "",
                    clause,
                    flags=re.IGNORECASE,
                ).strip(" ,;:")
                if clause:
                    clauses.append(clause)
                start = boundary
            final_clause = prompt[start:].strip(" ,;:")
            if final_clause:
                clauses.append(final_clause)
        if not clauses:
            clauses = [prompt.strip()]

        sequential = bool(re.search(r"\b(?:then|after that|afterward)\b", prompt, re.I))
        tasks = []
        for index, clause in enumerate(clauses, start=1):
            task_id = f"task_{index}"
            dependencies = (f"task_{index - 1}",) if sequential and index > 1 else ()
            tasks.append(
                PlannedTask(
                    id=task_id,
                    description=clause,
                    task_type=self._classify_heuristically(clause),
                    depends_on=dependencies,
                )
            )
        return TaskPlan(
            objective=prompt.strip(),
            tasks=tuple(tasks),
            source="heuristic",
        )

    def _plan_heuristically(self, prompt):
        return self._classify_heuristically(prompt)

    def _classify_heuristically(self, prompt: str) -> str:
        text = prompt.lower()
        coding_terms = (
            "code", "python", "javascript", "java", "algorithm", "function",
            "debug", "program", "api", "sql", "git", "class ",
        )
        data_terms = (
            "dataset", "csv", "data", "anomaly", "anomalies", "chart",
            "plot", "analysis", "statistics", "trend", "visual",
        )
        reasoning_terms = (
            "why", "because", "reason", "explain", "compare", "analyze",
            "evaluate", "proof", "solve",
        )

        if any(term in text for term in coding_terms):
            return "coding"
        if any(term in text for term in data_terms):
            return "data_analysis"
        if any(term in text for term in reasoning_terms):
            return "reasoning"
        return "general"
