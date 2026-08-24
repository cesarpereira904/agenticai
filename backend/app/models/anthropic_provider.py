import os

from langchain_anthropic import ChatAnthropic

from app.models.provider import ModelProvider


class AnthropicProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
    ):
        self.model = model
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")

        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required for the Anthropic provider."
            )

    def get_model(self) -> ChatAnthropic:
        return ChatAnthropic(
            model=self.model,
            api_key=self.api_key,
            temperature=0,
        )
