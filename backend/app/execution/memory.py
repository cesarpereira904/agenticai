from sqlalchemy.orm import Session

from app.db.models import WorkflowMemory


def get_memory(
    workflow_id: int,
    conversation_id: str,
    db: Session,
):
    messages = (
        db.query(WorkflowMemory)
        .filter(
            WorkflowMemory.workflow_id == workflow_id,
            WorkflowMemory.conversation_id == conversation_id,
        )
        .order_by(WorkflowMemory.id.asc())
        .all()
    )

    return [
        {
            "role": message.role,
            "content": message.content,
        }
        for message in messages
    ]


def save_message(
    workflow_id: int,
    conversation_id: str,
    role: str,
    content: str,
    db: Session,
):
    message = WorkflowMemory(
        workflow_id=workflow_id,
        conversation_id=conversation_id,
        role=role,
        content=content,
    )

    db.add(message)
    db.commit()
