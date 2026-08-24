import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Any
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import Workflow


router = APIRouter(prefix="/workflows", tags=["workflows"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class WorkflowExecute(BaseModel):
    input: Any = None
    conversation_id: str = "default"


class WorkflowCreate(BaseModel):
    name: str
    description: str | None = None
    active: bool = False
    definition: dict = {
        "nodes": [],
        "edges": [],
    }


class WorkflowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    active: bool | None = None
    definition: dict | None = None


def serialize_workflow(workflow: Workflow):
    return {
        "id": workflow.id,
        "name": workflow.name,
        "description": workflow.description,
        "active": workflow.active,
        "definition": json.loads(workflow.definition),
    }


@router.get("")
def list_workflows(db: Session = Depends(get_db)):
    workflows = db.query(Workflow).all()

    return [
        serialize_workflow(workflow)
        for workflow in workflows
    ]


@router.get("/{workflow_id}")
def get_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id)
        .first()
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    return serialize_workflow(workflow)


@router.post("")
def create_workflow(
    payload: WorkflowCreate,
    db: Session = Depends(get_db),
):
    workflow = Workflow(
        name=payload.name,
        description=payload.description,
        active=payload.active,
        definition=json.dumps(payload.definition),
    )

    db.add(workflow)
    db.commit()
    db.refresh(workflow)

    return serialize_workflow(workflow)


@router.put("/{workflow_id}")
def update_workflow(
    workflow_id: int,
    payload: WorkflowUpdate,
    db: Session = Depends(get_db),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id)
        .first()
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    updates = payload.model_dump(exclude_unset=True)

    if "definition" in updates:
        workflow.definition = json.dumps(
            updates.pop("definition")
        )

    for key, value in updates.items():
        setattr(workflow, key, value)

    db.commit()
    db.refresh(workflow)

    return serialize_workflow(workflow)


@router.delete("/{workflow_id}")
def delete_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
):
    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id)
        .first()
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    db.delete(workflow)
    db.commit()

    return {"deleted": True}



@router.post("/{workflow_id}/validate")
def validate_workflow(
    workflow_id: int,
    db: Session = Depends(get_db),
):
    from app.db.models import WorkflowEdge, WorkflowNode
    from app.execution.engine import WorkflowEngine

    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id)
        .first()
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    nodes = (
        db.query(WorkflowNode)
        .filter(WorkflowNode.workflow_id == workflow_id)
        .all()
    )

    edges = (
        db.query(WorkflowEdge)
        .filter(WorkflowEdge.workflow_id == workflow_id)
        .all()
    )

    definition = {
        "nodes": [
            {
                "id": node.node_id,
                "type": node.node_type,
                "configuration": json.loads(node.configuration),
            }
            for node in nodes
        ],
        "edges": [
            {
                "source": edge.source_node,
                "target": edge.target_node,
                "configuration": json.loads(edge.configuration),
            }
            for edge in edges
        ],
    }

    try:
        engine = WorkflowEngine(definition)

        return {
            "valid": True,
            "execution_order": [
                node["id"]
                for node in engine.plan()
            ],
        }

    except Exception as exc:
        return {
            "valid": False,
            "error": str(exc),
        }


@router.post("/{workflow_id}/execute")
def execute_workflow(
    workflow_id: int,
    payload: WorkflowExecute | None = None,
    db: Session = Depends(get_db),
):
    from app.db.models import WorkflowEdge, WorkflowNode
    from app.execution.engine import WorkflowEngine

    workflow = (
        db.query(Workflow)
        .filter(Workflow.id == workflow_id)
        .first()
    )

    if workflow is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found",
        )

    nodes = (
        db.query(WorkflowNode)
        .filter(WorkflowNode.workflow_id == workflow_id)
        .all()
    )

    edges = (
        db.query(WorkflowEdge)
        .filter(WorkflowEdge.workflow_id == workflow_id)
        .all()
    )

    definition = {
        "nodes": [
            {
                "id": node.node_id,
                "type": node.node_type,
                "configuration": json.loads(node.configuration),
            }
            for node in nodes
        ],
        "edges": [
            {
                "source": edge.source_node,
                "target": edge.target_node,
                "configuration": json.loads(edge.configuration),
            }
            for edge in edges
        ],
    }

    try:
        engine = WorkflowEngine(definition)

        results = engine.execute(
            input_data=(payload.input if payload else None),
            db=db,
            workflow_id=workflow_id,
            conversation_id=(
                payload.conversation_id
                if payload
                else "default"
            ),
        )

        return {
            "success": True,
            "workflow_id": workflow_id,
            "status": "completed",
            "results": results,
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }
