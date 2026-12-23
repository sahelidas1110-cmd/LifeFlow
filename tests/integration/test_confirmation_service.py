"""Integration tests for action confirmation services."""

from datetime import datetime, timedelta, timezone

import pytest

from lifeflow.backend.models.task import Task
from lifeflow.backend.services.confirmation_service import (
    create_pending_confirmation,
    execute_confirmed_task_deletion,
    get_pending_confirmation,
    process_confirmation,
)


def test_create_pending_confirmation(db_session):
    """Test creating a pending action confirmation."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    assert confirmation.action_id
    assert confirmation.action_type == "delete_task"
    assert confirmation.target_id == "123"
    assert confirmation.status == "pending"
    assert confirmation.action_data == {"task_id": 123}
    assert confirmation.expires_at > datetime.now(timezone.utc)


def test_get_pending_confirmation(db_session):
    """Test retrieving a pending confirmation."""

    created = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    retrieved = get_pending_confirmation(
        db=db_session,
        action_id=created.action_id,
    )

    assert retrieved.action_id == created.action_id
    assert retrieved.status == "pending"


def test_process_confirmation_approval(db_session):
    """Test approving a pending confirmation."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    result = process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    assert result.status == "approved"
    assert result.confirmed_at is not None


def test_process_confirmation_rejection(db_session):
    """Test rejecting a pending confirmation."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    result = process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="rejected",
    )

    assert result.status == "rejected"
    assert result.confirmed_at is not None


def test_process_confirmation_invalid_decision(db_session):
    """Test rejecting an invalid confirmation decision."""

    with pytest.raises(ValueError, match="Invalid confirmation decision"):
        process_confirmation(
            db=db_session,
            action_id="unused-action",
            decision="maybe",
        )


def test_expired_confirmation_is_marked_expired(db_session):
    """Test that an expired confirmation is marked as expired."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    confirmation.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    with pytest.raises(
        ValueError,
        match="Action confirmation has expired",
    ):
        get_pending_confirmation(
            db=db_session,
            action_id=confirmation.action_id,
        )

    db_session.refresh(confirmation)

    assert confirmation.status == "expired"


def test_expired_confirmation_cannot_be_approved(db_session):
    """Test that an expired action cannot be approved."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    confirmation.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    with pytest.raises(
        ValueError,
        match="Action confirmation has expired",
    ):
        process_confirmation(
            db=db_session,
            action_id=confirmation.action_id,
            decision="approved",
        )

    db_session.refresh(confirmation)

    assert confirmation.status == "expired"


def test_confirmation_cannot_be_processed_twice(db_session):
    """Test that an already approved confirmation cannot be reused."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="123",
        action_data={"task_id": 123},
    )

    process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    with pytest.raises(
        ValueError,
        match="no longer pending",
    ):
        process_confirmation(
            db=db_session,
            action_id=confirmation.action_id,
            decision="approved",
        )

    db_session.refresh(confirmation)

    assert confirmation.status == "approved"


def test_execute_confirmed_task_deletion(db_session):
    """Test deleting a task after its confirmation is approved."""

    task = Task(
        title="Task to delete",
        priority="medium",
        status="pending",
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id=str(task.id),
        action_data={"task_id": task.id},
    )

    process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    result = execute_confirmed_task_deletion(
        db=db_session,
        action_id=confirmation.action_id,
    )

    assert result.status == "executed"
    assert db_session.get(Task, task.id) is None


def test_unapproved_task_deletion_is_rejected(db_session):
    """Test that a task cannot be deleted without approval."""

    task = Task(
        title="Protected task",
        priority="medium",
        status="pending",
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id=str(task.id),
        action_data={"task_id": task.id},
    )

    with pytest.raises(
        ValueError,
        match="Action has not been approved",
    ):
        execute_confirmed_task_deletion(
            db=db_session,
            action_id=confirmation.action_id,
        )

    assert db_session.get(Task, task.id) is not None


def test_unsupported_confirmation_action_is_rejected(db_session):
    """Test that unsupported action types cannot be executed."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_note",
        target_id="123",
        action_data={"note_id": 123},
    )

    process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    with pytest.raises(
        ValueError,
        match="Unsupported confirmation action",
    ):
        execute_confirmed_task_deletion(
            db=db_session,
            action_id=confirmation.action_id,
        )

    db_session.refresh(confirmation)
    assert confirmation.status == "approved"


def test_executed_confirmation_cannot_be_reused(db_session):
    """Test that an executed confirmation cannot delete a task twice."""

    task = Task(
        title="One-time deletion",
        priority="medium",
        status="pending",
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id=str(task.id),
        action_data={"task_id": task.id},
    )

    process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    execute_confirmed_task_deletion(
        db=db_session,
        action_id=confirmation.action_id,
    )

    with pytest.raises(
        ValueError,
        match="Action has not been approved",
    ):
        execute_confirmed_task_deletion(
            db=db_session,
            action_id=confirmation.action_id,
        )

    db_session.refresh(confirmation)
    assert confirmation.status == "executed"
    assert db_session.get(Task, task.id) is None


def test_deletion_fails_when_task_does_not_exist(db_session):
    """Test that deletion fails if the target task no longer exists."""

    confirmation = create_pending_confirmation(
        db=db_session,
        action_type="delete_task",
        target_id="999999",
        action_data={"task_id": 999999},
    )

    process_confirmation(
        db=db_session,
        action_id=confirmation.action_id,
        decision="approved",
    )

    with pytest.raises(
        ValueError,
        match="The task no longer exists",
    ):
        execute_confirmed_task_deletion(
            db=db_session,
            action_id=confirmation.action_id,
        )

    db_session.refresh(confirmation)
    assert confirmation.status == "approved"
