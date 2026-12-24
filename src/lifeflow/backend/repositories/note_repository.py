from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from lifeflow.backend.models.note import Note


def create_note(db: Session, note_data: dict) -> Note:
    """Create and persist a new note."""

    note = Note(**note_data)

    db.add(note)
    db.commit()
    db.refresh(note)

    return note


def get_note_by_id(db: Session, note_id: int) -> Note | None:
    """Retrieve a note by its primary key."""

    return db.get(Note, note_id)


def get_all_notes(
    db: Session,
    skip: int = 0,
    limit: int = 10,
) -> list[Note]:
    """Retrieve notes with pagination."""

    statement = select(Note).order_by(Note.created_at.desc()).offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def update_note(
    db: Session,
    note: Note,
    update_data: dict,
) -> Note:
    """Update an existing note."""

    for field, value in update_data.items():
        setattr(note, field, value)

    db.commit()
    db.refresh(note)

    return note


def delete_note(db: Session, note: Note) -> None:
    """Delete an existing note."""

    db.delete(note)
    db.commit()


def delete_note_without_commit(db: Session, note: Note) -> None:
    """Delete a note without committing the transaction."""

    db.delete(note)


def search_notes(db: Session, query: str) -> list[Note]:
    """Search notes by title or content, case-insensitively."""

    statement = (
        select(Note)
        .where(
            or_(
                Note.title.ilike(f"%{query}%"),
                Note.content.ilike(f"%{query}%"),
            )
        )
        .order_by(Note.created_at.desc())
    )

    return list(db.scalars(statement).all())
