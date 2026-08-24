from langchain_openai import ChatOpenAI

from app.models.provider import ModelProvider


class OpenAICompatibleProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str = "not-needed",
    ):
        self.model = model
        self.base_url = base_url
        self.api_key = api_key

    def get_model(self) -> ChatOpenAI:
        return ChatOpenAI(
            model=self.model,
            base_url=self.base_url,
            api_key=self.api_key,
            temperature=0,
        )
