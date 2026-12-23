"""OpenAI API client configuration."""

from openai import OpenAI

from lifeflow.backend.core.config import settings


def get_openai_client() -> OpenAI:
    """Create and return an authenticated OpenAI client."""

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    return OpenAI(api_key=settings.openai_api_key)
