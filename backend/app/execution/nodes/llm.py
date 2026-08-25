from app.models.registry import ModelRegistry
from app.execution.data import stringify_input


def execute_llm_node(
    configuration: dict,
    input_data,
    db,
):
    provider_id = configuration.get("provider_id")

    if provider_id is None:
        raise ValueError(
            "LLM node requires provider_id"
        )

    model = ModelRegistry.get_model_for_configuration(
        configuration=configuration,
        db=db,
        temperature=configuration.get("temperature", 0),
        max_tokens=configuration.get("max_tokens", 1024),
    )

    system_prompt = configuration.get(
        "system_prompt",
        "",
    )

    user_prompt = configuration.get(
        "user_prompt",
        "{input}",
    )

    user_prompt = user_prompt.replace(
        "{input}",
        stringify_input(input_data),
    )

    messages = []

    if system_prompt:
        messages.append(
            (
                "system",
                system_prompt,
            )
        )

    messages.append(
        (
            "user",
            user_prompt,
        )
    )

    response = model.invoke(messages)

    if hasattr(response, "content"):
        return {"text": response.content}

    return {"text": str(response)}
