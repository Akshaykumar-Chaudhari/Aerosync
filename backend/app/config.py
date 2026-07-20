"""
Central configuration, read from environment variables (see .env.example).
Using pydantic-settings so every value is typed and overridable at deploy time.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # --- Database (PostgreSQL in prod, sqlite allowed for local smoke-testing) ---
    database_url: str = "postgresql+psycopg2://aerosync:aerosync@localhost:5432/aerosync"

    # --- LLM (Ollama, local inference) ---
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    llm_temperature: float = 0.1

    # --- Vector store ---
    vector_backend: str = "chroma"  # "chroma" (dev) or "milvus" (advanced/scale)
    chroma_persist_dir: str = "./chroma_store"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    milvus_uri: str = "http://localhost:19530"

    # --- Public data sources ---
    opensky_base_url: str = "https://opensky-network.org/api"
    opensky_username: str | None = None
    opensky_password: str | None = None

    # --- Aerosync business rule ---
    aerosync_trigger_minutes: int = 120  # 2 hours, per spec


settings = Settings()
