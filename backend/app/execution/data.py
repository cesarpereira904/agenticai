import json
from typing import Any


def stringify_input(value: Any) -> str:
    if isinstance(value, dict) and "text" in value:
        return str(value["text"])
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, default=str)
