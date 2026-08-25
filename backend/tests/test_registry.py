from app.db.models import ModelProviderConfig
from app.models.registry import ModelRegistry


def test_provider_resolution_uses_selected_enabled_provider(monkeypatch, db_session):
    provider = ModelProviderConfig(name="Local Qwen", provider_type="ollama", model="qwen3:8b", base_url="http://ollama:11434", enabled=True)
    db_session.add(provider)
    db_session.commit()
    captured = {}

    class FakeOllama:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def get_model(self):
            return "resolved-model"

    monkeypatch.setattr("app.models.registry.OllamaProvider", FakeOllama)
    assert ModelRegistry.get_model(provider.id, db_session, temperature=0.4, max_tokens=99) == "resolved-model"
    assert captured == {"model": "qwen3:8b", "base_url": "http://ollama:11434", "temperature": 0.4, "max_tokens": 99}
