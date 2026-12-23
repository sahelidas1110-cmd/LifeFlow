"""Database operations for Google Calendar connections."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from lifeflow.backend.models.calendar_connection import CalendarConnection


def get_calendar_connection(
    db: Session,
) -> CalendarConnection | None:
    """Retrieve the existing Google Calendar connection."""

    statement = select(CalendarConnection).limit(1)

    return db.scalar(statement)


def create_calendar_connection(
    db: Session,
    connection_data: dict,
) -> CalendarConnection:
    """Create a Google Calendar connection."""

    connection = CalendarConnection(**connection_data)

    try:
        db.add(connection)
        db.commit()
        db.refresh(connection)
    except Exception:
        db.rollback()
        raise

    return connection


def update_calendar_connection(
    db: Session,
    connection: CalendarConnection,
    connection_data: dict,
) -> CalendarConnection:
    """Update an existing Google Calendar connection."""

    try:
        for field, value in connection_data.items():
            setattr(connection, field, value)

        db.commit()
        db.refresh(connection)
    except Exception:
        db.rollback()
        raise

    return connection
