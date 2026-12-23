"""Google Calendar API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from lifeflow.backend.core.config import settings
from lifeflow.backend.database.dependencies import get_db
from lifeflow.backend.integrations.google_calendar.oauth import (
    create_oauth_flow,
    generate_authorization_url,
    get_google_account_email,
    store_oauth_state,
    validate_oauth_state,
)
from lifeflow.backend.services.calendar_service import (
    list_calendar_events,
    save_calendar_credentials,
)

calendar_router = APIRouter(
    prefix="/calendar",
    tags=["Calendar"],
)


@calendar_router.get("/authorize")
def authorize_google_calendar(request: Request) -> RedirectResponse:
    authorization_url, state, code_verifier = generate_authorization_url()

    store_oauth_state(
        request,
        state,
        code_verifier,
    )

    return RedirectResponse(url=authorization_url)


@calendar_router.get("/callback")
def google_calendar_callback(
    request: Request,
    db: Session = Depends(get_db),
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
) -> dict[str, str]:
    """Handle Google's OAuth callback and save credentials."""

    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google authorization failed: {error}",
        )

    if not code or not state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing OAuth authorization code or state.",
        )

    code_verifier = validate_oauth_state(request, state)

    flow = create_oauth_flow(code_verifier=code_verifier)
    flow.fetch_token(code=code)

    credentials = flow.credentials

    if not credentials.token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google did not provide an access token.",
        )

    try:
        google_email = get_google_account_email(credentials.token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google account email could not be verified.",
        ) from exc

    if (
        not settings.google_calendar_email
        or google_email.casefold() != settings.google_calendar_email.casefold()
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This Google account is not authorized for LifeFlow Calendar.",
        )

    save_calendar_credentials(
        db=db,
        google_email=google_email,
        credentials=credentials,
    )

    return {
        "message": "Google Calendar connected successfully.",
        "google_email": google_email,
    }


@calendar_router.get("/events")
def get_calendar_events(
    db: Session = Depends(get_db),
    max_results: int = Query(default=20, ge=1, le=100),
) -> dict:
    """Retrieve upcoming events from Google Calendar."""

    events = list_calendar_events(
        db=db,
        max_results=max_results,
    )

    return {
        "success": True,
        "message": "Calendar events retrieved successfully.",
        "data": events,
    }
