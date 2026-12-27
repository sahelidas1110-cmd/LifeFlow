"""Google Calendar API endpoints."""

from datetime import datetime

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
from lifeflow.backend.schemas.calendar import (
    CalendarAvailabilityRequest,
    CalendarEventCreate,
    CalendarEventUpdate,
)
from lifeflow.backend.services.calendar_service import (
    check_calendar_availability,
    create_calendar_event,
    get_calendar_event,
    list_calendar_events,
    save_calendar_credentials,
    update_calendar_event,
)
from lifeflow.backend.services.confirmation_service import (
    create_pending_confirmation,
)
from lifeflow.backend.repositories.calendar_connection_repository import (
    get_calendar_connection,
)

from lifeflow.backend.services.calendar_service import (
    get_calendar_credentials,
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


@calendar_router.get("/connection")
def get_google_calendar_connection(
    db: Session = Depends(get_db),
) -> dict:
    """Retrieve Google Calendar connection status."""

    connection = get_calendar_connection(db)

    return {
        "success": True,
        "message": "Google Calendar connection status retrieved successfully.",
        "data": {
            "connected": connection is not None,
            "google_email": connection.google_email if connection else None,
        },
    }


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

    saved_credentials = get_calendar_credentials(db)

    if saved_credentials is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google Calendar credentials were not persisted.",
        )

    return {
        "message": "Google Calendar connected successfully.",
        "google_email": google_email,
    }


@calendar_router.get("/events")
def get_calendar_events(
    db: Session = Depends(get_db),
    max_results: int = Query(default=20, ge=1, le=100),
    start_datetime: datetime | None = Query(default=None),
    end_datetime: datetime | None = Query(default=None),
) -> dict:
    """Retrieve upcoming Google Calendar events within an optional date range."""

    try:
        events = list_calendar_events(
            db=db,
            max_results=max_results,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
        )

        return {
            "success": True,
            "message": "Calendar events retrieved successfully.",
            "data": events,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@calendar_router.get("/events/{event_id}")
def get_calendar_event_endpoint(
    event_id: str,
    db: Session = Depends(get_db),
) -> dict:
    """Retrieve a single Google Calendar event."""

    event = get_calendar_event(
        db=db,
        event_id=event_id,
    )

    return {
        "success": True,
        "message": "Calendar event retrieved successfully.",
        "data": event,
    }


@calendar_router.post("/events", status_code=status.HTTP_201_CREATED)
def create_calendar_event_endpoint(
    request: CalendarEventCreate,
    db: Session = Depends(get_db),
) -> dict:
    """Create a new event in Google Calendar."""

    try:
        event = create_calendar_event(
            db=db,
            summary=request.summary,
            description=request.description,
            start_datetime=request.start_datetime,
            end_datetime=request.end_datetime,
            time_zone=request.time_zone,
        )

        return {
            "success": True,
            "message": "Calendar event created successfully.",
            "data": event,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@calendar_router.patch("/events/{event_id}")
def update_calendar_event_endpoint(
    event_id: str,
    request: CalendarEventUpdate,
    db: Session = Depends(get_db),
) -> dict:
    """Update an existing Google Calendar event."""

    try:
        update_data = request.model_dump(exclude_unset=True)

        event = update_calendar_event(
            db=db,
            event_id=event_id,
            **update_data,
        )

        return {
            "success": True,
            "message": "Calendar event updated successfully.",
            "data": event,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@calendar_router.post("/availability")
def check_calendar_availability_endpoint(
    request: CalendarAvailabilityRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Check availability in Google Calendar."""

    availability = check_calendar_availability(
        db=db,
        start_datetime=request.start_datetime,
        end_datetime=request.end_datetime,
    )

    return {
        "success": True,
        "message": "Calendar availability retrieved successfully.",
        "data": availability,
    }


@calendar_router.delete("/events/{event_id}")
def request_calendar_event_deletion(
    event_id: str,
    db: Session = Depends(get_db),
) -> dict:
    """Request confirmation before deleting a Calendar event."""

    try:
        confirmation = create_pending_confirmation(
            db=db,
            action_type="delete_calendar_event",
            target_id=event_id,
            action_data={
                "event_id": event_id,
            },
        )

        return {
            "success": True,
            "message": "Calendar event deletion requires confirmation.",
            "data": {
                "action_id": confirmation.action_id,
                "status": confirmation.status,
                "event_id": event_id,
            },
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
