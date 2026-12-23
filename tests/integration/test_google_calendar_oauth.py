"""Integration tests for Google Calendar OAuth."""

import time
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from lifeflow.backend.core.config import settings
from lifeflow.backend.integrations.google_calendar.oauth import (
    CALENDAR_SCOPES,
    create_oauth_flow,
    generate_authorization_url,
    store_oauth_state,
    validate_oauth_state,
)


def create_test_request() -> Request:
    """Create a request with an isolated session."""

    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "session": {},
        }
    )

    return request


def test_validate_valid_oauth_state():
    """Test that a valid OAuth state is accepted."""

    request = create_test_request()
    code_verifier = "test-code-verifier"

    store_oauth_state(request, "test-state", code_verifier)

    result = validate_oauth_state(request, "test-state")

    assert result == code_verifier
    assert "google_oauth_state" not in request.session


def test_validate_missing_code_verifier():
    """Test that a missing PKCE verifier is rejected."""

    request = create_test_request()

    store_oauth_state(
        request,
        "test-state",
        "test-code-verifier",
    )

    request.session["google_oauth_state"]["code_verifier"] = None

    with pytest.raises(HTTPException) as exc_info:
        validate_oauth_state(request, "test-state")

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "OAuth code verifier is missing. Please restart authorization."
    )


def test_validate_invalid_oauth_state():
    """Test that an invalid OAuth state is rejected."""

    request = create_test_request()

    store_oauth_state(
        request,
        "expected-state",
        "test-code-verifier",
    )

    with pytest.raises(HTTPException) as exc_info:
        validate_oauth_state(request, "incorrect-state")

    assert exc_info.value.status_code == 400


def test_validate_expired_oauth_state():
    """Test that an expired OAuth state is rejected."""

    request = create_test_request()

    store_oauth_state(
        request,
        "test-state",
        "test-code-verifier",
    )

    request.session["google_oauth_state"]["created_at"] = time.time() - 601

    with pytest.raises(HTTPException) as exc_info:
        validate_oauth_state(request, "test-state")

    assert exc_info.value.status_code == 400


def test_generate_google_authorization_url():
    """Test Google OAuth authorization URL generation."""

    authorization_url, state, code_verifier = generate_authorization_url()

    parsed_url = urlparse(authorization_url)
    query_params = parse_qs(parsed_url.query)

    assert parsed_url.scheme == "https"
    assert parsed_url.netloc == "accounts.google.com"
    assert parsed_url.path == "/o/oauth2/auth"

    assert query_params["client_id"]
    assert query_params["redirect_uri"]
    assert query_params["access_type"] == ["offline"]
    assert query_params["prompt"] == ["consent"]
    assert query_params["state"] == [state]

    # Verify PKCE configuration.
    assert code_verifier
    assert len(code_verifier) >= 43
    assert query_params["code_challenge"]
    assert query_params["code_challenge_method"] == ["S256"]

    scopes = query_params["scope"][0]

    assert "https://www.googleapis.com/auth/calendar.events" in scopes
    assert "https://www.googleapis.com/auth/calendar.freebusy" in scopes
    assert "openid" in scopes
    assert "https://www.googleapis.com/auth/userinfo.email" in scopes

    assert "https://www.googleapis.com/auth/calendar" not in scopes.split()


def test_create_oauth_flow_configuration():
    """Test Google OAuth flow client and redirect URI configuration."""

    code_verifier = "test-code-verifier"

    flow = create_oauth_flow(code_verifier=code_verifier)

    assert flow.client_config["client_id"]
    assert flow.client_config["client_secret"]
    assert flow.client_config["auth_uri"] == (
        "https://accounts.google.com/o/oauth2/auth"
    )
    assert flow.client_config["token_uri"] == ("https://oauth2.googleapis.com/token")
    assert flow.redirect_uri == settings.google_redirect_uri
    assert flow.oauth2session.scope == CALENDAR_SCOPES
    assert flow.code_verifier == code_verifier
