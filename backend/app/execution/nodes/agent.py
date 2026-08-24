from app.execution.memory import get_memory, save_message
from app.models.registry import ModelRegistry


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

    model = ModelRegistry.get_model(
        provider_id=provider_id,
        db=db,
    )

    prompt = configuration.get(
        "prompt",
        "Process the input.",
    )

    history = get_memory(
        workflow_id=workflow_id,
        conversation_id=conversation_id,
        db=db,
    )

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
            f"{prompt}\n\nInput:\n{input_data}",
        )
    )

    response = model.invoke(messages)

    output = (
        response.content
        if hasattr(response, "content")
        else str(response)
    )

    save_message(
        workflow_id=workflow_id,
        conversation_id=conversation_id,
        role="user",
        content=str(input_data),
        db=db,
    )

    save_message(
        workflow_id=workflow_id,
        conversation_id=conversation_id,
        role="assistant",
        content=output,
        db=db,
    )

    return output
