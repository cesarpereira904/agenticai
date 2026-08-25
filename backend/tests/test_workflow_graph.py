import json

from app.db.models import Workflow
from app.services.workflow_graph import load_workflow_graph


def test_graph_persistence_is_canonical_and_updates_snapshot(client, db_session):
    workflow = client.post("/workflows", json={"name": "Graph test"}).json()
    graph = {
        "nodes": [
            {"node_id": "trigger-1", "node_type": "trigger", "configuration": {"trigger_type": "manual"}, "position_x": 10, "position_y": 20},
            {"node_id": "llm-1", "node_type": "llm", "configuration": {"provider_id": 1, "user_prompt": "{input}"}, "position_x": 200, "position_y": 20},
        ],
        "edges": [{"source_node": "trigger-1", "target_node": "llm-1", "configuration": {}}],
    }
    assert client.put(f"/workflows/{workflow['id']}/graph", json=graph).status_code == 200
    returned_graph = client.get(f"/workflows/{workflow['id']}/graph").json()
    assert returned_graph["nodes"][1]["position"] == {"x": 200.0, "y": 20.0}
    assert returned_graph["nodes"][1]["configuration"]["provider_id"] == 1

    stored = db_session.get(Workflow, workflow["id"])
    assert json.loads(stored.definition)["nodes"][1]["type"] == "llm"


def test_legacy_definition_migrates_once_to_graph_records(db_session):
    workflow = Workflow(name="Legacy", definition=json.dumps({"nodes": [{"id": "trigger-1", "type": "trigger", "configuration": {}}], "edges": []}))
    db_session.add(workflow)
    db_session.commit()
    graph = load_workflow_graph(db_session, workflow)
    assert graph["nodes"] == [{"id": "trigger-1", "type": "trigger", "configuration": {}}]
