"""Pydantic schemas for Google Calendar operations."""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class CalendarEventCreate(BaseModel):
    """Schema for creating a Google Calendar event."""

    summary: str = Field(min_length=1, max_length=200)
    description: str | None = None
    start_datetime: datetime
    end_datetime: datetime
    time_zone: str = "Asia/Kolkata"

    @model_validator(mode="after")
    def validate_event_times(self):
        """Ensure event datetimes include timezone information."""

        if self.start_datetime.tzinfo is None:
            raise ValueError("Start datetime must include timezone information.")

        if self.end_datetime.tzinfo is None:
            raise ValueError("End datetime must include timezone information.")

        if self.end_datetime <= self.start_datetime:
            raise ValueError("End time must be after start time.")

        return self


class CalendarEventUpdate(BaseModel):
    """Schema for updating an existing Google Calendar event."""

    summary: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    start_datetime: datetime | None = None
    end_datetime: datetime | None = None
    time_zone: str | None = None

    @model_validator(mode="after")
    def validate_event_times(self):
        """Validate supplied event datetime information."""

        for field_name in ("start_datetime", "end_datetime"):
            event_datetime = getattr(self, field_name)

            if event_datetime is not None and event_datetime.tzinfo is None:
                raise ValueError(f"{field_name} must include timezone information.")

        if (
            self.start_datetime is not None
            and self.end_datetime is not None
            and self.end_datetime <= self.start_datetime
        ):
            raise ValueError("End time must be after start time.")

        return self


class CalendarAvailabilityRequest(BaseModel):
    """Schema for checking Google Calendar availability."""

    start_datetime: datetime
    end_datetime: datetime

    @model_validator(mode="after")
    def validate_availability_times(self):
        """Validate the requested availability time range."""

        if self.start_datetime.tzinfo is None:
            raise ValueError("Start datetime must include timezone information.")

        if self.end_datetime.tzinfo is None:
            raise ValueError("End datetime must include timezone information.")

        if self.end_datetime <= self.start_datetime:
            raise ValueError("End time must be after start time.")

        return self
