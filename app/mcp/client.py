import re

from .tool_registry import ToolRegistry
from .tools.calculator import CalculatorTool
from .tools.database import DatabaseTool
from .tools.visualization import VisualizationTool


class MCPClient:
    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or ToolRegistry()
        if not self.registry.list_tools():
            self.registry.register(CalculatorTool())
            self.registry.register(DatabaseTool())
            self.registry.register(VisualizationTool())

    def detect_tools(self, prompt: str) -> list[str]:
        text = prompt.lower()
        detected = []
        if re.search(r"[\d][\s]*[+\-*/^][\s]*[\d]", text) or any(
            term in text for term in ("calculate", "calculation", "compute")
        ):
            detected.append("calculator")
        if any(term in text for term in ("select ", "sql ", "query ", "database")):
            detected.append("database")
        if any(term in text for term in ("plot", "chart", "graph", "visualize", "visualization")):
            detected.append("visualization")
        return detected

    def execute(self, tool_name: str, **kwargs):
        return self.registry.execute(tool_name, **kwargs)