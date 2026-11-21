class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, tool) -> None:
        if not hasattr(tool, "name"):
            raise ValueError("Tool must define a name")
        if not hasattr(tool, "execute"):
            raise ValueError("Tool must define an execute method")
        self._tools[tool.name] = tool

    def get(self, name: str):
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Tool '{name}' is not registered") from exc

    def list_tools(self) -> list[str]:
        return sorted(self._tools)

    def execute(self, name: str, **kwargs):
        return self.get(name).execute(**kwargs)