"""Database operations for action confirmations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from lifeflow.backend.models.action_confirmation import ActionConfirmation


def create_confirmation(
    db: Session,
    confirmation_data: dict,
) -> ActionConfirmation:
    """Create and persist a new action confirmation."""

    confirmation = ActionConfirmation(**confirmation_data)

    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    return confirmation


def get_confirmation_by_action_id(
    db: Session,
    action_id: str,
    for_update: bool = False,
) -> ActionConfirmation | None:
    """Retrieve a confirmation by its unique action ID."""

    statement = select(ActionConfirmation).where(
        ActionConfirmation.action_id == action_id
    )

    if for_update:
        statement = statement.with_for_update()

    return db.scalar(statement)


def update_confirmation_status(
    db: Session,
    confirmation: ActionConfirmation,
    status: str,
) -> ActionConfirmation:
    """Update the status of an existing confirmation."""

    confirmation.status = status

    db.commit()
    db.refresh(confirmation)

    return confirmation
