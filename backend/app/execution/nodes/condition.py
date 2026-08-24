def execute_condition_node(
    configuration: dict,
    input_data,
):
    operator = configuration.get("operator", "equals")
    expected = configuration.get("value")

    if operator == "equals":
        result = input_data == expected

    elif operator == "not_equals":
        result = input_data != expected

    elif operator == "contains":
        result = str(expected) in str(input_data)

    elif operator == "not_contains":
        result = str(expected) not in str(input_data)

    elif operator == "is_true":
        result = bool(input_data) is True

    elif operator == "is_false":
        result = bool(input_data) is False

    else:
        raise ValueError(
            f"Unsupported condition operator: {operator}"
        )

    return result
