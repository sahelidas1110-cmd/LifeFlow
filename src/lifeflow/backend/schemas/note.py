from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NoteCreate(BaseModel):
    """Schema for creating a note."""

    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    category: str | None = Field(default=None, max_length=50)


class NoteUpdate(BaseModel):
    """Schema for updating an existing note."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=50)


class NoteResponse(BaseModel):
    """Schema for returning note information."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    category: str | None
    created_at: datetime
    updated_at: datetime
