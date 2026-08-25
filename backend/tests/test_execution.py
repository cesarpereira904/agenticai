from app.db.models import Workflow, WorkflowMemory
from app.execution.engine import WorkflowEngine
from app.execution.nodes.agent import execute_agent_node
from app.execution.nodes.llm import execute_llm_node
from app.models.registry import ModelRegistry


class FakeResponse:
    content = "model output"


class FakeModel:
    def __init__(self):
        self.messages = None

    def invoke(self, messages):
        self.messages = messages
        return FakeResponse()


def test_trigger_execution_returns_run_input():
    engine = WorkflowEngine({"nodes": [{"id": "trigger", "type": "trigger", "configuration": {}}], "edges": []})
    assert engine.execute(input_data="hello")["trigger"]["output"] == "hello"


def test_llm_execution_uses_configuration_and_normalizes_output(monkeypatch, db_session):
    fake = FakeModel()
    monkeypatch.setattr(ModelRegistry, "get_model", staticmethod(lambda **_: fake))
    output = execute_llm_node({"provider_id": 4, "system_prompt": "Be concise", "user_prompt": "Say: {input}", "temperature": 0.2, "max_tokens": 123}, "hello", db_session)
    assert output == {"text": "model output"}
    assert fake.messages == [("system", "Be concise"), ("user", "Say: hello")]


def test_trigger_to_llm_propagates_data(monkeypatch, db_session):
    fake = FakeModel()
    monkeypatch.setattr(ModelRegistry, "get_model", staticmethod(lambda **_: fake))
    engine = WorkflowEngine({"nodes": [{"id": "trigger", "type": "trigger", "configuration": {}}, {"id": "llm", "type": "llm", "configuration": {"provider_id": 1, "user_prompt": "Input: {input}"}}], "edges": [{"source": "trigger", "target": "llm", "configuration": {}}]})
    results = engine.execute(input_data="from trigger", db=db_session)
    assert results["llm"]["output"] == {"text": "model output"}
    assert fake.messages[-1] == ("user", "Input: from trigger")


def test_agent_execution_respects_memory_setting(monkeypatch, db_session):
    fake = FakeModel()
    workflow = Workflow(name="Memory")
    db_session.add(workflow)
    db_session.commit()
    monkeypatch.setattr(ModelRegistry, "get_model", staticmethod(lambda **_: fake))
    output = execute_agent_node({"provider_id": 1, "prompt": "Help", "memory_enabled": False}, "input", db_session, workflow.id, "default")
    assert output == "model output"
    assert db_session.query(WorkflowMemory).count() == 0

    execute_agent_node({"provider_id": 1, "prompt": "Help", "memory_enabled": True, "conversation_id": "thread-1"}, "input", db_session, workflow.id, "ignored")
    assert db_session.query(WorkflowMemory).filter(WorkflowMemory.conversation_id == "thread-1").count() == 2
