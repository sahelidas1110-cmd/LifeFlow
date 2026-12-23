"""Google Calendar API client."""

from googleapiclient.discovery import build


def get_calendar_api_client(db):
    """Build an authenticated Google Calendar API client."""

    from lifeflow.backend.services.calendar_service import (
        refresh_calendar_credentials,
    )

    credentials = refresh_calendar_credentials(db)

    return build(
        "calendar",
        "v3",
        credentials=credentials,
        cache_discovery=False,
    )
