def execute_loop_node(
    configuration: dict,
    input_data,
):
    items = input_data

    if not isinstance(items, list):
        raise ValueError("Loop node requires a list as input")

    max_items = configuration.get("max_items", 100)

    return {
        "items": items[:max_items],
        "count": min(len(items), max_items),
    }
