import re

from app.harness.task_planner import PlannedTask
from app.harness.validator import ValidationResult


class Orchestrator:
    def __init__(
        self,
        planner,
        router,
        validator,
        max_retries: int = 3,
        retriever=None,
        mcp_client=None,
        memory_manager=None,
    ):
        self.router = router
        self.planner = planner
        self.validator = validator
        self.max_retries = max_retries
        self.retriever = retriever
        self.mcp_client = mcp_client
        self.memory_manager = memory_manager
        self.last_task = None
        self.last_model = None
        self.last_tools = []
        self.last_task_results = []

    def run(self, prompt):
        self.last_task = None
        self.last_model = None
        self.last_tools = []
        self.last_task_results = []

        if callable(getattr(self.planner, "create_plan", None)):
            plan = self.planner.create_plan(prompt)
            objective = plan.objective
            tasks = self._order_tasks(plan.tasks)
        else:
            objective = prompt
            task_type = self.planner.plan(prompt)
            tasks = [
                PlannedTask(
                    id="task_1",
                    description=prompt,
                    task_type=task_type,
                )
            ]

        self.last_task = tasks[0].task_type if len(tasks) == 1 else "multi_task"
        results = {}
        tool_outputs = self._get_tool_outputs(prompt)

        for task in tasks:
            dependency_results = {
                dependency_id: results[dependency_id]
                for dependency_id in task.depends_on
            }
            task_prompt = self._build_task_prompt(
                objective,
                task,
                dependency_results,
                tool_outputs,
            )
            response, validation = self._execute_task(task, task_prompt)
            results[task.id] = response
            self.last_task_results.append({
                "id": task.id,
                "description": task.description,
                "task_type": task.task_type,
                "depends_on": list(task.depends_on),
                "model": self.last_model,
                "response": response,
                "validation": validation.to_dict(),
            })

        if len(tasks) == 1:
            return results[tasks[0].id]

        return "\n\n".join(
            f"### {task.description}\n{results[task.id]}"
            for task in tasks
        )

    @staticmethod
    def _order_tasks(tasks):
        tasks = list(tasks)
        if not tasks:
            raise ValueError("Task plan must contain at least one task")
        task_by_id = {}
        for task in tasks:
            if task.id in task_by_id:
                raise ValueError(f"Duplicate task ID: {task.id}")
            if not isinstance(task.depends_on, (list, tuple)):
                raise ValueError(f"Invalid dependencies for task '{task.id}'")
            task_by_id[task.id] = task

        for task in tasks:
            unknown = set(task.depends_on) - task_by_id.keys()
            if unknown:
                raise ValueError(
                    f"Task '{task.id}' depends on unknown task(s): "
                    f"{', '.join(sorted(unknown))}"
                )

        ordered = []
        completed = set()
        remaining = set(task_by_id)
        while remaining:
            ready = [
                task
                for task in tasks
                if task.id in remaining
                and set(task.depends_on).issubset(completed)
            ]
            if not ready:
                raise ValueError("Task dependencies contain a cycle")
            for task in ready:
                ordered.append(task)
                completed.add(task.id)
                remaining.remove(task.id)
        return ordered

    def _build_task_prompt(
        self,
        objective,
        task,
        dependency_results,
        tool_outputs,
    ):
        parts = [
            f"Overall user request:\n{objective}",
            f"Assigned subtask ({task.id}, {task.task_type}):\n{task.description}",
        ]
        if dependency_results:
            previous_results = "\n\n".join(
                f"[{dependency_id}]\n{result}"
                for dependency_id, result in dependency_results.items()
            )
            parts.append(
                "Use these prerequisite task results where relevant:\n"
                f"{previous_results}"
            )
        if tool_outputs:
            parts.append("Tool results:\n" + "\n".join(tool_outputs))

        if self.retriever is not None:
            context = self.retriever.build_context(task.description)
            if context:
                parts.append(
                    "Use the following retrieved context to answer accurately:\n"
                    f"{context}"
                )

        if self.memory_manager is not None:
            conversation_context = self.memory_manager.build_context()
            if conversation_context:
                parts.append(
                    "Use prior conversation context only when relevant:\n"
                    f"{conversation_context}"
                )

        return "\n\n".join(parts)

    def _get_tool_outputs(self, prompt):
        if self.mcp_client is None:
            return []

        outputs = []
        for tool_name in self.mcp_client.detect_tools(prompt):
            if tool_name not in self.last_tools:
                self.last_tools.append(tool_name)
            if tool_name == "calculator":
                expression_match = re.search(
                    r"(-?\d+(?:\.\d+)?\s*[+\-*/^]\s*-?\d+(?:\.\d+)?)",
                    prompt,
                )
                if expression_match:
                    result = self.mcp_client.execute(
                        "calculator",
                        expression=expression_match.group(1),
                    )
                    outputs.append(f"Calculator result: {result}")
            elif tool_name == "database":
                outputs.append(
                    "Database tool is available; provide an explicit "
                    "read-only SELECT query."
                )
            elif tool_name == "visualization":
                outputs.append(
                    "Visualization tool is available for bar-chart SVG output."
                )
        return outputs

    def _execute_task(self, task, task_prompt):
        already_tried = []
        failures = []
        last_error = None

        for _ in range(self.max_retries):
            route = self.router.route
            route_code = getattr(route, "__code__", None)
            try:
                if route_code and "prompt" in route_code.co_varnames:
                    model = route(task.task_type, already_tried, task_prompt)
                else:
                    model = route(task.task_type, already_tried)
            except Exception as exc:
                if not already_tried:
                    raise
                failures.append(f"Could not select a fallback model: {exc}")
                break

            self.last_model = model.name
            already_tried.append(model.name)

            try:
                response = model.generate(task_prompt)
            except Exception as exc:
                last_error = exc
                failures.append(f"{model.name} generation failed: {exc}")
                continue

            validation = self._validate_task(response, task)
            if validation.valid:
                return response, validation
            failures.append(
                f"{model.name} response failed validation: "
                f"{'; '.join(validation.errors)}"
            )

        message = (
            f"No valid response for task '{task.id}' "
            f"({task.task_type}) after {len(already_tried)} attempts. "
            + "; ".join(failures)
        )
        if last_error is not None:
            raise RuntimeError(message) from last_error
        raise RuntimeError(message)

    def _validate_task(self, response, task):
        check = getattr(self.validator, "check", None)
        if callable(check):
            return check(
                response,
                task_type=task.task_type,
                task_description=task.description,
            )

        valid = self.validator.validate(response)
        return ValidationResult(
            valid=valid,
            errors=() if valid else ("Response failed validation",),
            checks=("legacy_validator",),
        )
