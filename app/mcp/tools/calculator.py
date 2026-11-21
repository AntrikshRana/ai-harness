import ast
import operator


class CalculatorTool:
    name = "calculator"
    description = "Safely evaluate basic arithmetic expressions"

    _operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def execute(self, expression: str) -> dict:
        try:
            node = ast.parse(expression, mode="eval").body
            return {"success": True, "result": self._evaluate(node)}
        except (SyntaxError, ZeroDivisionError, ValueError, TypeError) as exc:
            return {"success": False, "error": str(exc)}

    def _evaluate(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in self._operators:
            return self._operators[type(node.op)](
                self._evaluate(node.left),
                self._evaluate(node.right),
            )
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._operators:
            return self._operators[type(node.op)](self._evaluate(node.operand))
        raise ValueError("Unsupported expression")