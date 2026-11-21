from app.mcp.client import MCPClient
from app.mcp.tool_registry import ToolRegistry


def test_calculator_tool():
    client = MCPClient()

    result = client.execute("calculator", expression="12 * (3 + 2)")

    assert result == {"success": True, "result": 60}


def test_calculator_rejects_invalid_expression():
    client = MCPClient()

    result = client.execute("calculator", expression="__import__('os')")

    assert result["success"] is False


def test_database_only_allows_read_queries():
    client = MCPClient()

    result = client.execute("database", query="DROP TABLE users")

    assert result["success"] is False
    assert "SELECT" in result["error"]


def test_database_select_query():
    client = MCPClient()
    tool = client.registry.get("database")
    tool.connection.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    tool.connection.execute("INSERT INTO users VALUES (1, 'Ada')")

    result = client.execute("database", query="SELECT * FROM users")

    assert result == {
        "success": True,
        "rows": [{"id": 1, "name": "Ada"}],
    }


def test_visualization_creates_svg():
    client = MCPClient()

    result = client.execute(
        "visualization",
        values={"A": 10, "B": 20},
        title="Progress",
    )

    assert result["success"] is True
    assert "<svg" in result["svg"]
    assert "Progress" in result["svg"]


def test_tool_detection():
    client = MCPClient()

    tools = client.detect_tools("Calculate 12 + 8 and visualize the result")

    assert "calculator" in tools
    assert "visualization" in tools


def test_tool_registry_lists_registered_tools():
    registry = ToolRegistry()
    client = MCPClient(registry)

    assert set(client.registry.list_tools()) == {
        "calculator",
        "database",
        "visualization",
    }