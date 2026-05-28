"""Central configuration. All env-driven, no secrets in code."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- LLM ---
    llm_provider: str = "anthropic"          # anthropic | openai
    llm_model: str = "claude-sonnet-4-5"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    llm_max_concurrency: int = 8             # global semaphore bound
    llm_max_retries: int = 4

    # --- State / infra ---
    postgres_dsn: str = "postgresql://app:app@postgres:5432/app"
    redis_url: str = "redis://redis:6379/0"

    # --- Vector store (LlamaIndex) ---
    vector_backend: str = "pgvector"         # pgvector | qdrant
    qdrant_url: str = "http://qdrant:6333"
    embed_model: str = "text-embedding-3-small"

    # --- MCP ---
    mcp_search_url: str = "http://mcp-search:9000/mcp"

    # --- Graph guardrails ---
    graph_recursion_limit: int = 25          # hard cap on agent steps

    # --- Observability ---
    otel_endpoint: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
