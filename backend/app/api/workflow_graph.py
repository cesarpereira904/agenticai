import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import Workflow, WorkflowNode, WorkflowEdge
from app.services.workflow_graph import load_workflow_graph, replace_workflow_graph


router = APIRouter(
    prefix="/workflows/{workflow_id}/graph",
    tags=["workflow-graph"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_workflow(workflow_id: int, db: Session):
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

    return workflow


class NodeCreate(BaseModel):
    node_id: str
    node_type: str
    configuration: dict = {}
    position_x: float = 0
    position_y: float = 0


class EdgeCreate(BaseModel):
    source_node: str
    target_node: str
    configuration: dict = {}


class GraphUpdate(BaseModel):
    nodes: list[NodeCreate] = []
    edges: list[EdgeCreate] = []


@router.get("")
def get_graph(
    workflow_id: int,
    db: Session = Depends(get_db),
):
    get_workflow(workflow_id, db)

    workflow = get_workflow(workflow_id, db)
    return load_workflow_graph(db, workflow, include_positions=True)


@router.put("")
def replace_graph(
    workflow_id: int,
    payload: GraphUpdate,
    db: Session = Depends(get_db),
):
    workflow = get_workflow(workflow_id, db)
    try:
        result = replace_workflow_graph(db, workflow, payload.model_dump())
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "success": True,
        **result,
    }


@router.post("/nodes")
def create_node(
    workflow_id: int,
    payload: NodeCreate,
    db: Session = Depends(get_db),
):
    get_workflow(workflow_id, db)

    existing = (
        db.query(WorkflowNode)
        .filter(
            WorkflowNode.workflow_id == workflow_id,
            WorkflowNode.node_id == payload.node_id,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Node ID already exists in this workflow",
        )

    node = WorkflowNode(
        workflow_id=workflow_id,
        node_id=payload.node_id,
        node_type=payload.node_type,
        configuration=json.dumps(payload.configuration),
        position_x=payload.position_x,
        position_y=payload.position_y,
    )

    db.add(node)
    db.commit()
    db.refresh(node)

    return {
        "id": node.node_id,
        "type": node.node_type,
        "configuration": payload.configuration,
        "position": {
            "x": node.position_x,
            "y": node.position_y,
        },
    }


@router.post("/edges")
def create_edge(
    workflow_id: int,
    payload: EdgeCreate,
    db: Session = Depends(get_db),
):
    get_workflow(workflow_id, db)

    source = (
        db.query(WorkflowNode)
        .filter(
            WorkflowNode.workflow_id == workflow_id,
            WorkflowNode.node_id == payload.source_node,
        )
        .first()
    )

    target = (
        db.query(WorkflowNode)
        .filter(
            WorkflowNode.workflow_id == workflow_id,
            WorkflowNode.node_id == payload.target_node,
        )
        .first()
    )

    if not source or not target:
        raise HTTPException(
            status_code=400,
            detail="Source and target nodes must exist",
        )

    edge = WorkflowEdge(
        workflow_id=workflow_id,
        source_node=payload.source_node,
        target_node=payload.target_node,
        configuration=json.dumps(payload.configuration),
    )

    db.add(edge)
    db.commit()
    db.refresh(edge)

    return {
        "source": edge.source_node,
        "target": edge.target_node,
        "configuration": payload.configuration,
    }


@router.delete("/nodes/{node_id}")
def delete_node(
    workflow_id: int,
    node_id: str,
    db: Session = Depends(get_db),
):
    get_workflow(workflow_id, db)

    node = (
        db.query(WorkflowNode)
        .filter(
            WorkflowNode.workflow_id == workflow_id,
            WorkflowNode.node_id == node_id,
        )
        .first()
    )

    if node is None:
        raise HTTPException(
            status_code=404,
            detail="Node not found",
        )

    db.query(WorkflowEdge).filter(
        WorkflowEdge.workflow_id == workflow_id,
        (
            (WorkflowEdge.source_node == node_id)
            | (WorkflowEdge.target_node == node_id)
        ),
    ).delete(synchronize_session=False)

    db.delete(node)
    db.commit()

    return {"deleted": True}


@router.delete("/edges")
def delete_edge(
    workflow_id: int,
    source_node: str,
    target_node: str,
    db: Session = Depends(get_db),
):
    get_workflow(workflow_id, db)

    edge = (
        db.query(WorkflowEdge)
        .filter(
            WorkflowEdge.workflow_id == workflow_id,
            WorkflowEdge.source_node == source_node,
            WorkflowEdge.target_node == target_node,
        )
        .first()
    )

    if edge is None:
        raise HTTPException(
            status_code=404,
            detail="Edge not found",
        )

    db.delete(edge)
    db.commit()

    return {"deleted": True}
