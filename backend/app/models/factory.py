from app.config import (
    ANTHROPIC_API_KEY,
    MODEL_API_KEY,
    MODEL_BASE_URL,
    MODEL_NAME,
    MODEL_PROVIDER,
)
from app.models.anthropic_provider import AnthropicProvider
from app.models.ollama_provider import OllamaProvider
from app.models.openai_compatible_provider import OpenAICompatibleProvider


def create_model():
    if MODEL_PROVIDER == "ollama":
        return OllamaProvider(
            model=MODEL_NAME,
            base_url=MODEL_BASE_URL,
        ).get_model()

    if MODEL_PROVIDER == "anthropic":
        return AnthropicProvider(
            model=MODEL_NAME,
            api_key=ANTHROPIC_API_KEY,
        ).get_model()

    if MODEL_PROVIDER == "openai_compatible":
        return OpenAICompatibleProvider(
            model=MODEL_NAME,
            base_url=MODEL_BASE_URL,
            api_key=MODEL_API_KEY,
        ).get_model()

    raise ValueError(
        f"Unsupported model provider: {MODEL_PROVIDER}"
    )
