"""Business logic for action confirmations."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from lifeflow.backend.models.action_confirmation import ActionConfirmation
from lifeflow.backend.repositories.confirmation_repository import (
    create_confirmation,
    get_confirmation_by_action_id,
    update_confirmation_status,
)
from lifeflow.backend.repositories.note_repository import (
    delete_note_without_commit,
    get_note_by_id,
)
from lifeflow.backend.repositories.task_repository import (
    delete_task_without_commit,
    get_task_by_id,
)
from lifeflow.backend.services.calendar_service import (
    delete_calendar_event,
)


def create_pending_confirmation(
    db: Session,
    action_type: str,
    target_id: str,
    action_data: dict,
) -> ActionConfirmation:
    """Create a pending confirmation for a destructive action."""

    confirmation_data = {
        "action_id": str(uuid4()),
        "action_type": action_type,
        "target_id": target_id,
        "action_data": action_data,
        "status": "pending",
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
    }

    return create_confirmation(
        db=db,
        confirmation_data=confirmation_data,
    )


def get_pending_confirmation(
    db: Session,
    action_id: str,
) -> ActionConfirmation:
    """Retrieve a pending confirmation by its action ID."""

    confirmation = get_confirmation_by_action_id(
        db=db,
        action_id=action_id,
    )

    if confirmation is None:
        raise ValueError("Action confirmation not found.")

    if confirmation.status != "pending":
        raise ValueError("Action confirmation is no longer pending.")

    if confirmation.expires_at <= datetime.now(timezone.utc):
        update_confirmation_status(
            db=db,
            confirmation=confirmation,
            status="expired",
        )
        raise ValueError("Action confirmation has expired.")

    return confirmation


def process_confirmation(
    db: Session,
    action_id: str,
    decision: str,
) -> ActionConfirmation:
    """Process an approval or rejection of a pending action."""

    if decision not in ("approved", "rejected"):
        raise ValueError("Invalid confirmation decision.")

    confirmation = get_pending_confirmation(
        db=db,
        action_id=action_id,
    )

    confirmation.confirmed_at = datetime.now(timezone.utc)

    confirmation = update_confirmation_status(
        db=db,
        confirmation=confirmation,
        status=decision,
    )

    return confirmation


def execute_confirmed_task_deletion(
    db: Session,
    action_id: str,
) -> ActionConfirmation:
    """Execute an approved task deletion atomically."""

    confirmation = get_confirmation_by_action_id(
        db=db,
        action_id=action_id,
        for_update=True,
    )

    if confirmation is None:
        raise ValueError("Action confirmation not found.")

    if confirmation.status != "approved":
        raise ValueError("Action has not been approved or was already processed.")

    if confirmation.action_type != "delete_task":
        raise ValueError("Unsupported confirmation action.")

    try:
        task_id = int(confirmation.target_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid task ID in confirmation.") from exc

    task = get_task_by_id(db=db, task_id=task_id)

    if task is None:
        raise ValueError("The task no longer exists.")

    try:
        delete_task_without_commit(db=db, task=task)
        confirmation.status = "executed"
        db.commit()
        db.refresh(confirmation)

    except Exception:
        db.rollback()
        raise

    return confirmation


def execute_confirmed_note_deletion(
    db: Session,
    action_id: str,
) -> ActionConfirmation:
    """Execute an approved note deletion atomically."""

    confirmation = get_confirmation_by_action_id(
        db=db,
        action_id=action_id,
        for_update=True,
    )

    if confirmation is None:
        raise ValueError("Action confirmation not found.")

    if confirmation.status != "approved":
        raise ValueError("Action has not been approved or was already processed.")

    if confirmation.action_type != "delete_note":
        raise ValueError("Unsupported confirmation action.")

    try:
        note_id = int(confirmation.target_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid note ID in confirmation.") from exc

    note = get_note_by_id(db=db, note_id=note_id)

    if note is None:
        raise ValueError("The note no longer exists.")

    try:
        delete_note_without_commit(db=db, note=note)
        confirmation.status = "executed"

        db.commit()
        db.refresh(confirmation)

    except Exception:
        db.rollback()
        raise

    return confirmation


def execute_confirmed_calendar_event_deletion(
    db: Session,
    action_id: str,
) -> ActionConfirmation:
    """Execute an approved Google Calendar event deletion."""

    confirmation = get_confirmation_by_action_id(
        db=db,
        action_id=action_id,
        for_update=True,
    )

    if confirmation is None:
        raise ValueError("Action confirmation not found.")

    if confirmation.status != "approved":
        raise ValueError("Action has not been approved or was already processed.")

    if confirmation.action_type != "delete_calendar_event":
        raise ValueError("Unsupported confirmation action.")

    event_id = confirmation.target_id

    if not event_id:
        raise ValueError("Invalid calendar event ID in confirmation.")

    try:
        delete_calendar_event(
            db=db,
            event_id=event_id,
        )

        confirmation.status = "executed"

        db.commit()
        db.refresh(confirmation)

    except Exception:
        db.rollback()
        raise

    return confirmation


def execute_confirmed_action(
    db: Session,
    action_id: str,
) -> ActionConfirmation:
    """Execute an approved destructive action based on its type."""

    confirmation = get_confirmation_by_action_id(
        db=db,
        action_id=action_id,
    )

    if confirmation is None:
        raise ValueError("Action confirmation not found.")

    action_handlers = {
        "delete_task": execute_confirmed_task_deletion,
        "delete_note": execute_confirmed_note_deletion,
        "delete_calendar_event": execute_confirmed_calendar_event_deletion,
    }

    handler = action_handlers.get(confirmation.action_type)

    if handler is None:
        raise ValueError("Unsupported confirmation action.")

    return handler(
        db=db,
        action_id=action_id,
    )
