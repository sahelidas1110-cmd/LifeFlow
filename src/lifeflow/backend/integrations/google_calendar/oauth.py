"""Google Calendar OAuth configuration."""

import time

import requests
from fastapi import HTTPException, Request, status
from google_auth_oauthlib.flow import Flow

from lifeflow.backend.core.config import settings

CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.freebusy",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]


def create_oauth_flow(code_verifier: str | None = None) -> Flow:
    """Create a Google OAuth authorization flow."""

    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }

    flow = Flow.from_client_config(
        client_config=client_config,
        scopes=CALENDAR_SCOPES,
        code_verifier=code_verifier,
    )

    flow.redirect_uri = settings.google_redirect_uri

    return flow


def generate_authorization_url() -> tuple[str, str, str]:
    """Generate the Google OAuth authorization URL, state, and PKCE verifier."""

    flow = create_oauth_flow()

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    return authorization_url, state, flow.code_verifier


def store_oauth_state(
    request: Request,
    state: str,
    code_verifier: str,
) -> None:
    """Store OAuth state, PKCE verifier, and creation timestamp."""

    request.session["google_oauth_state"] = {
        "value": state,
        "code_verifier": code_verifier,
        "created_at": time.time(),
    }


def validate_oauth_state(
    request: Request,
    received_state: str,
) -> str:
    """Validate OAuth state, enforce expiration, and return the PKCE verifier."""

    stored_state = request.session.pop("google_oauth_state", None)

    if not stored_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state is missing. Please restart authorization.",
        )

    stored_value = stored_state.get("value")
    code_verifier = stored_state.get("code_verifier")
    created_at = stored_state.get("created_at")

    if not stored_value or stored_value != received_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state. Please restart authorization.",
        )

    if not code_verifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth code verifier is missing. Please restart authorization.",
        )

    if not created_at or time.time() - created_at > 600:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state has expired. Please restart authorization.",
        )

    return code_verifier


def get_google_account_email(access_token: str) -> str:
    """Retrieve and verify the authenticated Google account email."""

    response = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )

    response.raise_for_status()

    account_data = response.json()

    email = account_data.get("email")
    email_verified = account_data.get("verified_email", False)

    if not email:
        raise ValueError("Google account email could not be retrieved.")

    if not email_verified:
        raise ValueError("Google account email is not verified.")

    return email
