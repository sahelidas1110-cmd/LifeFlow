"""Action confirmation API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from lifeflow.backend.database.dependencies import get_db
from lifeflow.backend.schemas.confirmation import (
    ActionConfirmationRequest,
    ActionConfirmationResponse,
    ActionExecutionRequest,
)
from lifeflow.backend.services.confirmation_service import (
    execute_confirmed_task_deletion,
    process_confirmation,
)

confirmation_router = APIRouter(
    prefix="/confirmations",
    tags=["Confirmations"],
)


@confirmation_router.post(
    "/decision",
    response_model=ActionConfirmationResponse,
)
def confirm_action(
    request: ActionConfirmationRequest,
    db: Session = Depends(get_db),
) -> ActionConfirmationResponse:
    """Approve or reject a pending action."""

    try:
        confirmation = process_confirmation(
            db=db,
            action_id=request.action_id,
            decision=request.decision,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return ActionConfirmationResponse(
        action_id=confirmation.action_id,
        status=confirmation.status,
        message=f"Action {confirmation.status} successfully.",
    )


@confirmation_router.post(
    "/execute",
    response_model=ActionConfirmationResponse,
)
def execute_action(
    request: ActionExecutionRequest,
    db: Session = Depends(get_db),
) -> ActionConfirmationResponse:
    """Execute an approved destructive action."""

    try:
        confirmation = execute_confirmed_task_deletion(
            db=db,
            action_id=request.action_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return ActionConfirmationResponse(
        action_id=confirmation.action_id,
        status=confirmation.status,
        message=f"Action {confirmation.status} successfully.",
    )
