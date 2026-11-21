import sqlite3


class DatabaseTool:
    name = "database"
    description = "Execute read-only SQLite SQL queries"

    def __init__(self, database: str = ":memory:"):
        self.connection = sqlite3.connect(database)
        self.connection.row_factory = sqlite3.Row

    def execute(self, query: str) -> dict:
        statement = query.strip()
        if not statement:
            return {"success": False, "error": "Query cannot be empty"}

        operation = statement.lstrip().split(None, 1)[0].lower()
        if operation not in {"select", "pragma"}:
            return {"success": False, "error": "Only SELECT and PRAGMA queries are allowed"}

        try:
            cursor = self.connection.execute(statement)
            rows = [dict(row) for row in cursor.fetchall()]
            return {"success": True, "rows": rows}
        except sqlite3.Error as exc:
            return {"success": False, "error": str(exc)}

    def close(self) -> None:
        self.connection.close()