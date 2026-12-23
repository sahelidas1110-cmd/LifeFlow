"""Integration tests for action confirmation API."""

from unittest.mock import MagicMock

from lifeflow.backend.api.v1 import confirmations as confirmation_api


def test_confirm_action_approval(client, monkeypatch):
    """Test approving a pending action through the API."""

    mock_confirmation = MagicMock()
    mock_confirmation.action_id = "test-action-123"
    mock_confirmation.status = "approved"

    mock_process_confirmation = MagicMock(return_value=mock_confirmation)

    monkeypatch.setattr(
        confirmation_api,
        "process_confirmation",
        mock_process_confirmation,
    )

    response = client.post(
        "/api/v1/confirmations/decision",
        json={
            "action_id": "test-action-123",
            "decision": "approved",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "action_id": "test-action-123",
        "status": "approved",
        "message": "Action approved successfully.",
    }

    mock_process_confirmation.assert_called_once()


def test_confirm_action_invalid_decision(client):
    """Test rejecting an invalid confirmation decision."""

    response = client.post(
        "/api/v1/confirmations/decision",
        json={
            "action_id": "test-action-123",
            "decision": "maybe",
        },
    )

    assert response.status_code == 422


def test_execute_confirmed_action(client, monkeypatch):
    """Test executing an approved action through the API."""

    mock_confirmation = MagicMock()
    mock_confirmation.action_id = "test-action-123"
    mock_confirmation.status = "executed"

    mock_execute = MagicMock(return_value=mock_confirmation)

    monkeypatch.setattr(
        confirmation_api,
        "execute_confirmed_task_deletion",
        mock_execute,
    )

    response = client.post(
        "/api/v1/confirmations/execute",
        json={"action_id": "test-action-123"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "action_id": "test-action-123",
        "status": "executed",
        "message": "Action executed successfully.",
    }

    mock_execute.assert_called_once()


def test_execute_unapproved_action_returns_400(client, monkeypatch):
    """Test that an unapproved action cannot be executed through the API."""

    mock_execute = MagicMock(
        side_effect=ValueError("Action has not been approved or was already processed.")
    )

    monkeypatch.setattr(
        confirmation_api,
        "execute_confirmed_task_deletion",
        mock_execute,
    )

    response = client.post(
        "/api/v1/confirmations/execute",
        json={"action_id": "test-action-123"},
    )

    assert response.status_code == 400
    assert "Action has not been approved" in response.json()["detail"]

    mock_execute.assert_called_once()
