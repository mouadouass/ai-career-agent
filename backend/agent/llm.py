from functools import lru_cache

from langchain_ollama import ChatOllama

MODEL = "qwen2.5:1.5b"


@lru_cache(maxsize=8)
def get_llm(num_predict: int = 256) -> ChatOllama:
    """Un seul modèle local ; num_predict limite la longueur de la réponse (CPU lent)."""
    return ChatOllama(model=MODEL, temperature=0, num_ctx=4096, num_predict=num_predict)