from abc import ABC, abstractmethod
from typing import Any


class ModelProvider(ABC):

    @abstractmethod
    def get_model(self) -> Any:
        """Return a LangChain-compatible chat model."""
        raise NotImplementedError
