from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from lifeflow.backend.models.note import Note
from lifeflow.backend.repositories.note_repository import (
    create_note,
    delete_note,
    get_all_notes,
    get_note_by_id,
    search_notes,
    update_note,
)
from lifeflow.backend.schemas.note import NoteCreate, NoteUpdate


def create_note_service(db: Session, note_data: NoteCreate) -> Note:
    """Handle the business logic for creating a note."""

    validated_data = note_data.model_dump()

    return create_note(db, validated_data)


def get_note_service(db: Session, note_id: int) -> Note:
    """Retrieve a note or raise an error if it doesn't exist."""

    note = get_note_by_id(db, note_id)

    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note with ID {note_id} not found.",
        )

    return note


def get_all_notes_service(
    db: Session,
    skip: int = 0,
    limit: int = 10,
) -> list[Note]:
    """Retrieve notes with pagination."""

    return get_all_notes(db, skip=skip, limit=limit)


def update_note_service(
    db: Session,
    note_id: int,
    note_data: NoteUpdate,
) -> Note:
    """Update an existing note."""

    note = get_note_service(db, note_id)

    update_data = note_data.model_dump(exclude_unset=True)

    for field in ("title", "content"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null.",
            )

    if not update_data:
        return note

    return update_note(db, note, update_data)


def delete_note_service(db: Session, note_id: int) -> None:
    """Delete an existing note."""

    note = get_note_service(db, note_id)

    delete_note(db, note)


def search_notes_service(db: Session, query: str) -> list[Note]:
    """Search notes by title or content."""

    normalized_query = query.strip()

    if not normalized_query:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Search query cannot be empty.",
        )

    return search_notes(db, normalized_query)
