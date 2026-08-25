from sqlalchemy.orm import Session

from app.db.models import ModelProviderConfig
from app.models.anthropic_provider import AnthropicProvider
from app.models.ollama_provider import OllamaProvider
from app.models.openai_compatible_provider import OpenAICompatibleProvider


class ModelRegistry:

    @staticmethod
    def normalize_base_url(base_url: str | None) -> str:
        return (base_url or "").strip().rstrip("/")

    @staticmethod
    def get_provider(
        provider_id: int,
        db: Session,
        *,
        enabled_only: bool = True,
    ) -> ModelProviderConfig | None:
        query = db.query(ModelProviderConfig).filter(
            ModelProviderConfig.id == provider_id,
        )

        if enabled_only:
            query = query.filter(ModelProviderConfig.enabled == True)

        return query.first()

    @staticmethod
    def find_provider_by_identity(
        *,
        db: Session,
        provider_type: str | None,
        model: str | None,
        base_url: str | None = None,
        enabled_only: bool = True,
    ) -> ModelProviderConfig | None:
        if not provider_type or not model:
            return None

        normalized_base_url = ModelRegistry.normalize_base_url(
            base_url
        )
        query = db.query(ModelProviderConfig).filter(
            ModelProviderConfig.provider_type == provider_type,
            ModelProviderConfig.model == model,
            ModelProviderConfig.base_url
            == normalized_base_url,
        )

        if enabled_only:
            query = query.filter(ModelProviderConfig.enabled == True)

        matches = query.order_by(ModelProviderConfig.id).all()

        if len(matches) > 1:
            raise ValueError(
                "Multiple providers share the same identity: "
                f"{provider_type}/{model} @ {normalized_base_url}"
            )

        return matches[0] if matches else None

    @staticmethod
    def stamp_configuration_provider_identity(
        configuration: dict,
        db: Session,
    ) -> dict:
        provider_id = configuration.get("provider_id")

        if provider_id in (None, ""):
            return configuration

        provider = ModelRegistry.get_provider(
            provider_id=int(provider_id),
            db=db,
            enabled_only=False,
        )

        if provider is None:
            return configuration

        stamped = dict(configuration)
        stamped["provider_id"] = provider.id
        stamped["provider_type"] = provider.provider_type
        stamped["provider_model"] = provider.model
        stamped["provider_base_url"] = (
            ModelRegistry.normalize_base_url(provider.base_url)
        )
        return stamped

    @staticmethod
    def resolve_provider_from_configuration(
        configuration: dict,
        db: Session,
        *,
        enabled_only: bool = True,
    ) -> ModelProviderConfig:
        provider_id = configuration.get("provider_id")
        provider = None

        if provider_id not in (None, ""):
            provider = ModelRegistry.get_provider(
                provider_id=int(provider_id),
                db=db,
                enabled_only=enabled_only,
            )

        if provider is None:
            provider = ModelRegistry.find_provider_by_identity(
                db=db,
                provider_type=configuration.get("provider_type"),
                model=configuration.get("provider_model"),
                base_url=configuration.get("provider_base_url"),
                enabled_only=enabled_only,
            )

        if provider is None:
            raise ValueError(
                "Configured provider could not be resolved. "
                f"provider_id={provider_id}, "
                f"provider_type={configuration.get('provider_type')}, "
                f"provider_model={configuration.get('provider_model')}"
            )

        configuration["provider_id"] = provider.id
        configuration["provider_type"] = provider.provider_type
        configuration["provider_model"] = provider.model
        configuration["provider_base_url"] = (
            ModelRegistry.normalize_base_url(provider.base_url)
        )
        return provider

    @staticmethod
    def _build_model(
        provider: ModelProviderConfig,
        *,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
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
    def get_model(
        provider_id: int,
        db: Session,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        provider = ModelRegistry.get_provider(
            provider_id=provider_id,
            db=db,
            enabled_only=True,
        )

        if provider is None:
            raise ValueError(
                f"Active provider {provider_id} not found"
            )

        return ModelRegistry._build_model(
            provider,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    @staticmethod
    def get_model_for_configuration(
        configuration: dict,
        db: Session,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        provider = ModelRegistry.resolve_provider_from_configuration(
            configuration=configuration,
            db=db,
            enabled_only=True,
        )
        return ModelRegistry._build_model(
            provider,
            temperature=temperature,
            max_tokens=max_tokens,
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
