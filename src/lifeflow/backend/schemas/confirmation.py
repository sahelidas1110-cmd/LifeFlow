"""Pydantic schemas for action confirmations."""

from typing import Literal

from pydantic import BaseModel, Field


class ActionConfirmationRequest(BaseModel):
    """Request to approve or reject a pending action."""

    action_id: str = Field(
        min_length=1,
        description="Unique identifier of the pending action.",
    )

    decision: Literal["approved", "rejected"] = Field(
        description="User's confirmation decision.",
    )


class ActionExecutionRequest(BaseModel):
    """Request to execute an approved action."""

    action_id: str = Field(
        min_length=1,
        description="Unique identifier of the approved action.",
    )


class ActionConfirmationResponse(BaseModel):
    """Response after processing an action confirmation."""

    action_id: str
    status: Literal["approved", "rejected", "executed"]
    message: str
