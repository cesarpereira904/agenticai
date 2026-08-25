from sqlalchemy.orm import Session

from app.db.models import ModelProviderConfig
from app.models.anthropic_provider import AnthropicProvider
from app.models.ollama_provider import OllamaProvider
from app.models.openai_compatible_provider import OpenAICompatibleProvider


class ModelRegistry:

    @staticmethod
    def get_model(
        provider_id: int,
        db: Session,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        provider = (
            db.query(ModelProviderConfig)
            .filter(
                ModelProviderConfig.id == provider_id,
                ModelProviderConfig.enabled == True,
            )
            .first()
        )

        if provider is None:
            raise ValueError(
                f"Active provider {provider_id} not found"
            )

        if provider.provider_type == "ollama":
            return OllamaProvider(
                model=provider.model,
                base_url=provider.base_url or "http://ollama:11434",
                temperature=temperature,
                max_tokens=max_tokens,
            ).get_model()

        if provider.provider_type == "anthropic":
            return AnthropicProvider(
                model=provider.model,
                api_key=provider.api_key,
                temperature=temperature,
                max_tokens=max_tokens,
            ).get_model()

        if provider.provider_type == "openai_compatible":
            return OpenAICompatibleProvider(
                model=provider.model,
                base_url=provider.base_url or "",
                api_key=provider.api_key or "not-needed",
                temperature=temperature,
                max_tokens=max_tokens,
            ).get_model()

        raise ValueError(
            f"Unsupported provider type: {provider.provider_type}"
        )

    @staticmethod
    def get_active_model(db: Session):
        provider = (
            db.query(ModelProviderConfig)
            .filter(ModelProviderConfig.enabled == True)
            .first()
        )

        if provider is None:
            raise ValueError("No active model provider configured")

        return ModelRegistry.get_model(
            provider_id=provider.id,
            db=db,
        )
