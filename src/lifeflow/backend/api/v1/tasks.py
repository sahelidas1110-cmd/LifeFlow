from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from lifeflow.backend.database.dependencies import get_db
from lifeflow.backend.schemas.common import APIResponse
from lifeflow.backend.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)
from lifeflow.backend.services.confirmation_service import (
    create_pending_confirmation,
)
from lifeflow.backend.services.task_service import (
    create_task_service,
    delete_task_service,
    get_all_tasks_service,
    get_task_service,
    update_task_service,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    response_model=APIResponse[TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task_endpoint(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Create a new productivity task."""

    task = create_task_service(db, task_data)

    return APIResponse(
        message="Task created successfully.",
        data=TaskResponse.model_validate(task),
    )


@router.get(
    "/{task_id}",
    response_model=APIResponse[TaskResponse],
)
def get_task_endpoint(
    task_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Retrieve a task by its ID."""

    task = get_task_service(db, task_id)

    return APIResponse(
        message="Task retrieved successfully.",
        data=TaskResponse.model_validate(task),
    )


@router.get(
    "",
    response_model=APIResponse[list[TaskResponse]],
)
def get_all_tasks_endpoint(
    db: Session = Depends(get_db),
) -> APIResponse[list[TaskResponse]]:
    """Retrieve all productivity tasks."""

    tasks = get_all_tasks_service(db)

    return APIResponse(
        message="Tasks retrieved successfully.",
        data=[TaskResponse.model_validate(task) for task in tasks],
    )


@router.patch(
    "/{task_id}",
    response_model=APIResponse[TaskResponse],
)
def update_task_endpoint(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
) -> APIResponse[TaskResponse]:
    """Update an existing productivity task."""

    task = update_task_service(db, task_id, task_data)

    return APIResponse(
        message="Task updated successfully.",
        data=TaskResponse.model_validate(task),
    )


@router.delete(
    "/{task_id}",
    response_model=APIResponse[None],
)
def delete_task_endpoint(
    task_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[None]:
    """Delete an existing productivity task."""

    delete_task_service(db, task_id)

    return APIResponse(
        message="Task deleted successfully.",
    )


@router.post(
    "/{task_id}/request-deletion",
    response_model=APIResponse[dict],
    status_code=status.HTTP_202_ACCEPTED,
)
def request_task_deletion_endpoint(
    task_id: int,
    db: Session = Depends(get_db),
) -> APIResponse[dict]:
    """Request confirmation before deleting a task."""

    task = get_task_service(db, task_id)

    confirmation = create_pending_confirmation(
        db=db,
        action_type="delete_task",
        target_id=str(task.id),
        action_data={
            "task_id": task.id,
            "title": task.title,
        },
    )

    return APIResponse(
        message="Task deletion confirmation requested.",
        data={
            "action_id": confirmation.action_id,
            "status": confirmation.status,
        },
    )
