from langchain_core.tools import tool


@tool
def calculator(expression: str) -> str:
    """Calculate a basic mathematical expression. Use this for arithmetic."""
    try:
        allowed = set("0123456789+-*/(). %")
        if not all(char in allowed for char in expression):
            return "Error: expression contains unsupported characters."

        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)

    except Exception as exc:
        return f"Error: {exc}"
