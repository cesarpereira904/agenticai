import json
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import Workflow, WorkflowEdge, WorkflowNode


def _parse(value: str | None, fallback: Any) -> Any:
    try:
        return json.loads(value or "")
    except (TypeError, json.JSONDecodeError):
        return fallback


def graph_from_records(db: Session, workflow_id: int, include_positions: bool = False) -> dict:
    nodes = (
        db.query(WorkflowNode)
        .filter(WorkflowNode.workflow_id == workflow_id)
        .order_by(WorkflowNode.id)
        .all()
    )
    edges = (
        db.query(WorkflowEdge)
        .filter(WorkflowEdge.workflow_id == workflow_id)
        .order_by(WorkflowEdge.id)
        .all()
    )

    graph_nodes = []
    for node in nodes:
        graph_node = {
            "id": node.node_id,
            "type": node.node_type,
            "configuration": _parse(node.configuration, {}),
        }
        if include_positions:
            graph_node["position"] = {"x": node.position_x, "y": node.position_y}
        graph_nodes.append(graph_node)

    return {
        "nodes": graph_nodes,
        "edges": [
            {
                "source": edge.source_node,
                "target": edge.target_node,
                "configuration": _parse(edge.configuration, {}),
            }
            for edge in edges
        ],
    }


def _legacy_graph(workflow: Workflow) -> dict:
    definition = _parse(workflow.definition, {"nodes": [], "edges": []})
    return {
        "nodes": definition.get("nodes", []),
        "edges": definition.get("edges", []),
    }


def load_workflow_graph(
    db: Session,
    workflow: Workflow,
    include_positions: bool = False,
    migrate_legacy: bool = True,
) -> dict:
    graph = graph_from_records(db, workflow.id, include_positions=include_positions)
    if graph["nodes"] or not migrate_legacy:
        return graph

    legacy_graph = _legacy_graph(workflow)
    if not legacy_graph["nodes"]:
        return graph

    replace_workflow_graph(db, workflow, legacy_graph)
    db.commit()
    return graph_from_records(db, workflow.id, include_positions=include_positions)


def replace_workflow_graph(db: Session, workflow: Workflow, graph: dict) -> dict:
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    node_ids = {node["id"] if "id" in node else node["node_id"] for node in nodes}

    for edge in edges:
        source = edge.get("source", edge.get("source_node"))
        target = edge.get("target", edge.get("target_node"))
        if source not in node_ids or target not in node_ids:
            raise ValueError("Every edge must reference nodes in the workflow graph")

    db.query(WorkflowEdge).filter(WorkflowEdge.workflow_id == workflow.id).delete(
        synchronize_session=False
    )
    db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow.id).delete(
        synchronize_session=False
    )

    snapshot_nodes = []
    for node in nodes:
        node_id = node.get("id", node.get("node_id"))
        node_type = node.get("type", node.get("node_type"))
        configuration = node.get("configuration", {})
        position = node.get("position", {})
        db.add(
            WorkflowNode(
                workflow_id=workflow.id,
                node_id=node_id,
                node_type=node_type,
                configuration=json.dumps(configuration),
                position_x=node.get("position_x", position.get("x", 0)),
                position_y=node.get("position_y", position.get("y", 0)),
            )
        )
        snapshot_nodes.append(
            {"id": node_id, "type": node_type, "configuration": configuration}
        )

    for edge in edges:
        db.add(
            WorkflowEdge(
                workflow_id=workflow.id,
                source_node=edge.get("source", edge.get("source_node")),
                target_node=edge.get("target", edge.get("target_node")),
                configuration=json.dumps(edge.get("configuration", {})),
            )
        )

    # Compatibility only: this snapshot is derived from the canonical graph tables.
    workflow.definition = json.dumps(
        {
            "nodes": snapshot_nodes,
            "edges": [
                {
                    "source": edge.get("source", edge.get("source_node")),
                    "target": edge.get("target", edge.get("target_node")),
                    "configuration": edge.get("configuration", {}),
                }
                for edge in edges
            ],
        }
    )
    db.add(workflow)
    return {"nodes": len(nodes), "edges": len(edges)}
