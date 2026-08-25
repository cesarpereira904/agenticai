from langchain_openai import ChatOpenAI

from app.models.provider import ModelProvider


class OpenAICompatibleProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str = "not-needed",
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        self.model = model
        self.base_url = base_url
        self.api_key = api_key
        self.temperature = temperature if temperature is not None else 0
        self.max_tokens = max_tokens

    def get_model(self) -> ChatOpenAI:
        return ChatOpenAI(
            model=self.model,
            base_url=self.base_url,
            api_key=self.api_key,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
