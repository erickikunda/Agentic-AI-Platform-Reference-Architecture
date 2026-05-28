"""Provider-agnostic LLM access. LangChain used ONLY for abstraction + structured output."""
import asyncio
from functools import lru_cache
from langchain_core.language_models import BaseChatModel
from app.core.config import get_settings

# Global semaphore: bounds concurrent LLM calls across the whole worker process,
# protecting provider rate limits regardless of how many graph runs are in flight.
_settings = get_settings()
LLM_SEMAPHORE = asyncio.Semaphore(_settings.llm_max_concurrency)


@lru_cache
def get_llm() -> BaseChatModel:
    s = get_settings()
    if s.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=s.llm_model,
            api_key=s.anthropic_api_key,
            max_retries=s.llm_max_retries,   # built-in exponential backoff
            timeout=60,
        )
    if s.llm_provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=s.llm_model,
            api_key=s.openai_api_key,
            max_retries=s.llm_max_retries,
            timeout=60,
        )
    raise ValueError(f"Unknown provider: {s.llm_provider}")


async def ainvoke_bounded(model, messages):
    """Always call the model through the semaphore to cap concurrency."""
    async with LLM_SEMAPHORE:
        return await model.ainvoke(messages)
