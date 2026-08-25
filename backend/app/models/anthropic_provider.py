import os

from langchain_anthropic import ChatAnthropic

from app.models.provider import ModelProvider


class AnthropicProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        temperature: float | int | None = None,
        max_tokens: int | None = None,
    ):
        self.model = model
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.temperature = temperature if temperature is not None else 0
        self.max_tokens = max_tokens

        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required for the Anthropic provider."
            )

    def get_model(self) -> ChatAnthropic:
        return ChatAnthropic(
            model=self.model,
            api_key=self.api_key,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
