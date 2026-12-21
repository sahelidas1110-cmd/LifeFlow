from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

DataT = TypeVar("DataT")


class APIResponse(BaseModel, Generic[DataT]):
    """Standard structure for successful API responses."""

    model_config = ConfigDict(from_attributes=True)

    success: bool = True
    message: str
    data: DataT | None = None


class ErrorResponse(BaseModel):
    """Standard structure for API error responses."""

    success: bool = False
    message: str
    error_code: str
