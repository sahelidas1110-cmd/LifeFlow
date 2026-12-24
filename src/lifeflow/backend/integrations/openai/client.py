"""OpenAI API client configuration."""

from openai import AsyncOpenAI, OpenAI

from lifeflow.backend.core.config import settings


def get_openai_client() -> OpenAI:
    """Create and return an authenticated OpenAI client."""

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    return OpenAI(api_key=settings.openai_api_key)


def get_async_openai_client() -> AsyncOpenAI:
    """Create and return an authenticated asynchronous OpenAI client."""

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    return AsyncOpenAI(api_key=settings.openai_api_key)
