import os


MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "ollama")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3:8b")
MODEL_BASE_URL = os.getenv("MODEL_BASE_URL", "http://ollama:11434")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL_API_KEY = os.getenv("MODEL_API_KEY", "")
