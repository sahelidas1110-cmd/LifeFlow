"""OpenAI API client configuration."""

from langsmith.wrappers import wrap_openai
from openai import AsyncOpenAI, OpenAI

from lifeflow.backend.core.config import settings


def get_openai_client() -> OpenAI:
    """Create and return a traced OpenAI client."""

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    client = OpenAI(api_key=settings.openai_api_key)
    return wrap_openai(client)


def get_async_openai_client() -> AsyncOpenAI:
    """Create and return a traced asynchronous OpenAI client."""

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    return wrap_openai(client)
