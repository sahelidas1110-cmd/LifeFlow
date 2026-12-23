"""AI Assistant business logic."""

from lifeflow.backend.core.config import settings
from lifeflow.backend.integrations.openai.client import get_openai_client


def generate_ai_response(message: str) -> str:
    """Generate an AI response to the user's message."""

    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {
                "role": "user",
                "content": message,
            }
        ],
    )

    return response.choices[0].message.content or ""
