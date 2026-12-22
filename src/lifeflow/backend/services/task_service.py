from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from lifeflow.backend.models.task import Task
from lifeflow.backend.repositories.task_repository import (
    create_task,
    delete_task,
    get_all_tasks,
    get_task_by_id,
    update_task,
)
from lifeflow.backend.schemas.task import TaskCreate, TaskUpdate


def create_task_service(db: Session, task_data: TaskCreate) -> Task:
    """Handle the business logic for creating a task."""

    validated_data = task_data.model_dump()

    return create_task(db, validated_data)


def get_task_service(db: Session, task_id: int) -> Task:
    """Retrieve a task or raise an error if it doesn't exist."""

    task = get_task_by_id(db, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found.",
        )

    return task


def get_all_tasks_service(db: Session) -> list[Task]:
    """Retrieve all tasks."""

    return get_all_tasks(db)


def update_task_service(
    db: Session,
    task_id: int,
    task_data: TaskUpdate,
) -> Task:
    """Update an existing task."""

    task = get_task_service(db, task_id)

    update_data = task_data.model_dump(exclude_unset=True)

    for field in ("title", "priority", "status"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null.",
            )

    if not update_data:
        return task

    return update_task(db, task, update_data)


def delete_task_service(db: Session, task_id: int) -> None:
    """Delete an existing task."""

    task = get_task_service(db, task_id)

    delete_task(db, task)
