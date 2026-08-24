from langchain_ollama import ChatOllama

from app.models.provider import ModelProvider


class OllamaProvider(ModelProvider):

    def __init__(
        self,
        model: str,
        base_url: str,
    ):
        self.model = model
        self.base_url = base_url

    def get_model(self) -> ChatOllama:
        return ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=0,
            reasoning=False,
            num_predict=512,
        )
