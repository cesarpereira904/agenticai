from app.execution.memory import get_memory, save_message
from app.models.registry import ModelRegistry
from app.execution.data import stringify_input


def execute_agent_node(
    configuration: dict,
    input_data,
    db,
    workflow_id: int,
    conversation_id: str,
):
    provider_id = configuration.get("provider_id")

    if provider_id is None:
        raise ValueError(
            "Agent node requires provider_id"
        )

    model = ModelRegistry.get_model_for_configuration(
        configuration=configuration,
        db=db,
    )

    prompt = configuration.get(
        "prompt",
        "Process the input.",
    )

    memory_enabled = configuration.get("memory_enabled", True)
    configured_conversation_id = configuration.get("conversation_id") or conversation_id
    history = get_memory(
        workflow_id=workflow_id,
        conversation_id=configured_conversation_id,
        db=db,
    ) if memory_enabled else []

    messages = [
        (
            message["role"],
            message["content"],
        )
        for message in history
    ]

    messages.append(
        (
            "user",
            f"{prompt}\n\nInput:\n{stringify_input(input_data)}",
        )
    )

    response = model.invoke(messages)

    output = (
        response.content
        if hasattr(response, "content")
        else str(response)
    )

    if not memory_enabled:
        return output

    save_message(
        workflow_id=workflow_id,
        conversation_id=configured_conversation_id,
        role="user",
        content=stringify_input(input_data),
        db=db,
    )

    save_message(
        workflow_id=workflow_id,
        conversation_id=configured_conversation_id,
        role="assistant",
        content=output,
        db=db,
    )

    return output
