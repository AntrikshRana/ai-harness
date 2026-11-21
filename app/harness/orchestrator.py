# from app.harness.model_router import ModelRouter
# from app.harness.task_planner import TaskPlanner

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
    
    def run(self, prompt):
        task = self.planner.plan(prompt)
        self.last_task = task
        self.last_model = None
        self.last_tools = []
        already_tried = []
        last_error = None

        for _ in range(self.max_retries):
            if "prompt" in getattr(self.router.route, "__code__", ()).co_varnames:
                model = self.router.route(task, already_tried, prompt)
            else:
                model = self.router.route(task, already_tried)
            self.last_model = model.name
            already_tried.append(model.name)

            try:
                execution_prompt = prompt
                tool_outputs = []
                if self.mcp_client is not None:
                    for tool_name in self.mcp_client.detect_tools(prompt):
                        self.last_tools.append(tool_name)
                        if tool_name == "calculator":
                            import re
                            expression_match = re.search(
                                r"(-?\d+(?:\.\d+)?\s*[+\-*/^]\s*-?\d+(?:\.\d+)?)",
                                prompt,
                            )
                            if expression_match:
                                result = self.mcp_client.execute(
                                    "calculator",
                                    expression=expression_match.group(1),
                                )
                                tool_outputs.append(
                                    f"Calculator result: {result}"
                                )
                        elif tool_name == "database":
                            tool_outputs.append(
                                "Database tool is available; provide an explicit "
                                "read-only SELECT query."
                            )
                        elif tool_name == "visualization":
                            tool_outputs.append(
                                "Visualization tool is available for bar-chart SVG output."
                            )
                if self.retriever is not None:
                    context = self.retriever.build_context(prompt)
                    if context:
                        execution_prompt = (
                            "Use the following retrieved context to answer accurately.\n\n"
                            f"{context}\n\n"
                            f"User request: {prompt}"
                        )
                if tool_outputs:
                    execution_prompt = (
                        "Use these tool results when answering.\n\n"
                        + "\n".join(tool_outputs)
                        + "\n\n"
                        + execution_prompt
                    )
                if self.memory_manager is not None:
                    conversation_context = self.memory_manager.build_context()
                    if conversation_context:
                        execution_prompt = (
                            "Use prior conversation context only when relevant.\n\n"
                            f"{conversation_context}\n\n"
                            f"{execution_prompt}"
                        )
                response = model.generate(execution_prompt)
            except Exception as exc:
                last_error = exc
                continue

            valid = self.validator.validate(response)

            if valid:
                return response

        raise RuntimeError(
            f"No valid response for task '{task}' after {len(already_tried)} attempts"
        )
