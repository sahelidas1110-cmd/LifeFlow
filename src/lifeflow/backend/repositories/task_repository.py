from sqlalchemy import select
from sqlalchemy.orm import Session

from lifeflow.backend.models.task import Task


def create_task(db: Session, task_data: dict) -> Task:
    """Create and persist a new task."""

    task = Task(**task_data)

    db.add(task)
    db.commit()
    db.refresh(task)

    return task


def get_task_by_id(db: Session, task_id: int) -> Task | None:
    """Retrieve a task by its primary key."""

    return db.get(Task, task_id)


def get_all_tasks(db: Session) -> list[Task]:
    """Retrieve all tasks from the database."""

    statement = select(Task).order_by(Task.created_at.desc())

    return list(db.scalars(statement).all())


def update_task(
    db: Session,
    task: Task,
    update_data: dict,
) -> Task:
    """Update an existing task."""

    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task


def delete_task(db: Session, task: Task) -> None:
    """Delete an existing task."""

    db.delete(task)
    db.commit()


def delete_task_without_commit(db: Session, task: Task) -> None:
    """Stage task deletion without committing the transaction."""

    db.delete(task)
