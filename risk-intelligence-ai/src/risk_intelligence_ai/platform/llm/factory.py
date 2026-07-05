import os

from langchain_openai import ChatOpenAI

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env


def get_chat_model(model_name: str | None = None, *, temperature: float = 0) -> ChatOpenAI:
    return ChatOpenAI(
        model=model_name or os.environ["DEFAULT_MODEL_NAME"],
        temperature=temperature,
        api_key=os.environ["OPENAI_API_KEY"],
    )
