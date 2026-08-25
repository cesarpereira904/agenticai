from langchain_ollama import ChatOllama

from app.models.provider import ModelProvider


class OllamaProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        base_url: str,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        self.model = model
        self.base_url = base_url
        self.temperature = temperature if temperature is not None else 0
        self.max_tokens = max_tokens if max_tokens is not None else 512

    def get_model(self) -> ChatOllama:
        return ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=self.temperature,
            reasoning=False,
            num_predict=self.max_tokens,
        )
