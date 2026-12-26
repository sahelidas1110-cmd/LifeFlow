from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from lifeflow.backend.database.dependencies import get_db
from lifeflow.backend.schemas.common import APIResponse
from lifeflow.backend.schemas.note import (
    NoteCreate,
    NoteResponse,
    NoteUpdate,
)
from lifeflow.backend.services.confirmation_service import (
    create_pending_confirmation,
)
from lifeflow.backend.services.note_service import (
    create_note_service,
    delete_note_service,
    get_all_notes_service,
    get_note_service,
    search_notes_service,
    update_note_service,
)

router = APIRouter(prefix="/notes", tags=["Notes"])


@router.post(
    "",
    response_model=APIResponse[NoteResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_note_endpoint(
    note_data: NoteCreate,
    db: Session = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Create a new note."""

    note = create_note_service(db, note_data)

    return APIResponse(
        message="Note created successfully.",
        data=NoteResponse.model_validate(note),
    )


@router.get(
    "/search",
    response_model=APIResponse[list[NoteResponse]],
)
def search_notes_endpoint(
    query: str = Query(min_length=1),
    db: Session = Depends(get_db),
) -> APIResponse[list[NoteResponse]]:
    """Search notes by title or content."""

    notes = search_notes_service(db, query)

    return APIResponse(
        message="Notes search completed successfully.",
        data=[NoteResponse.model_validate(note) for note in notes],
    )


@router.get(
    "/{note_id}",
    response_model=APIResponse[NoteResponse],
)
def get_note_endpoint(
    note_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Retrieve a note by its ID."""

    note = get_note_service(db, note_id)

    return APIResponse(
        message="Note retrieved successfully.",
        data=NoteResponse.model_validate(note),
    )


@router.get(
    "",
    response_model=APIResponse[list[NoteResponse]],
)
def get_all_notes_endpoint(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> APIResponse[list[NoteResponse]]:
    """Retrieve notes with pagination."""

    notes = get_all_notes_service(db, skip=skip, limit=limit)

    return APIResponse(
        message="Notes retrieved successfully.",
        data=[NoteResponse.model_validate(note) for note in notes],
    )


@router.patch(
    "/{note_id}",
    response_model=APIResponse[NoteResponse],
)
def update_note_endpoint(
    note_id: int,
    note_data: NoteUpdate,
    db: Session = Depends(get_db),
) -> APIResponse[NoteResponse]:
    """Update an existing note."""

    note = update_note_service(db, note_id, note_data)

    return APIResponse(
        message="Note updated successfully.",
        data=NoteResponse.model_validate(note),
    )


@router.delete(
    "/{note_id}",
    response_model=APIResponse[None],
)
def delete_note_endpoint(
    note_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete an existing note."""

    delete_note_service(db, note_id)

    return APIResponse(
        message="Note deleted successfully.",
    )


@router.post(
    "/{note_id}/request-deletion",
    response_model=APIResponse[dict],
    status_code=status.HTTP_202_ACCEPTED,
)
def request_note_deletion_endpoint(
    note_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[dict]:
    """Request confirmation before deleting a note."""

    note = get_note_service(db, note_id)

    confirmation = create_pending_confirmation(
        db=db,
        action_type="delete_note",
        target_id=str(note.id),
        action_data={
            "note_id": note.id,
            "title": note.title,
        },
    )

    return APIResponse(
        message="Note deletion confirmation requested.",
        data={
            "action_id": confirmation.action_id,
            "status": confirmation.status,
        },
    )
