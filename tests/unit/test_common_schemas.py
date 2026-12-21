from lifeflow.backend.schemas.common import APIResponse, ErrorResponse


def test_success_response_schema():
    """Verify the successful API response structure."""

    response = APIResponse[dict](
        message="Task retrieved successfully.",
        data={"id": 1, "title": "Complete documentation"},
    )

    assert response.success is True
    assert response.message == "Task retrieved successfully."
    assert response.data["id"] == 1


def test_error_response_schema():
    """Verify the error API response structure."""

    response = ErrorResponse(
        message="Resource not found.",
        error_code="NOT_FOUND",
    )

    assert response.success is False
    assert response.message == "Resource not found."
    assert response.error_code == "NOT_FOUND"
