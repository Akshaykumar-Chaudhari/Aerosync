from app.config import settings


def get_llm(temperature: float | None = None):
    """
    Returns a ChatOllama client pointed at a local Ollama server.
    Requires `ollama serve` running and the model pulled:
        ollama pull llama3.1:8b

    Import is deliberately local to this function (not top-of-file): importing
    langchain_ollama pulls in a fairly heavy dependency chain, and keeping it lazy
    means anything that only needs the *type* of this module (e.g. tests that
    monkeypatch get_llm entirely) never has to pay that cost.
    """
    from langchain_ollama import ChatOllama

    return ChatOllama(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        temperature=temperature if temperature is not None else settings.llm_temperature,
    )
