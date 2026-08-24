from dataclasses import dataclass
from typing import Optional


@dataclass
class ModelConfig:
    provider: str
    model: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None
