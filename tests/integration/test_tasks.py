from fastapi.testclient import TestClient


def test_create_task(client: TestClient):
    """Verify that a task can be created."""

    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Complete LifeFlow backend",
            "description": "Implement Task CRUD operations.",
            "priority": "high",
            "status": "pending",
            "due_date": "2026-12-30",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["success"] is True
    assert data["data"]["title"] == "Complete LifeFlow backend"
    assert data["data"]["priority"] == "high"
    assert data["data"]["status"] == "pending"


def test_get_task(client: TestClient):
    """Verify that an existing task can be retrieved."""

    create_response = client.post(
        "/api/v1/tasks",
        json={"title": "Test task"},
    )

    task_id = create_response.json()["data"]["id"]

    response = client.get(f"/api/v1/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == task_id


def test_get_all_tasks(client: TestClient):
    """Verify that all tasks can be retrieved."""

    client.post("/api/v1/tasks", json={"title": "First task"})
    client.post("/api/v1/tasks", json={"title": "Second task"})

    response = client.get("/api/v1/tasks")

    assert response.status_code == 200
    assert len(response.json()["data"]) == 2


def test_update_task(client: TestClient):
    """Verify that an existing task can be updated."""

    create_response = client.post(
        "/api/v1/tasks",
        json={"title": "Original title"},
    )

    task_id = create_response.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "Updated title", "priority": "high"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["title"] == "Updated title"
    assert response.json()["data"]["priority"] == "high"


def test_delete_task(client: TestClient):
    """Verify that an existing task can be deleted."""

    create_response = client.post(
        "/api/v1/tasks",
        json={"title": "Task to delete"},
    )

    task_id = create_response.json()["data"]["id"]

    response = client.delete(f"/api/v1/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json()["success"] is True

    get_response = client.get(f"/api/v1/tasks/{task_id}")

    assert get_response.status_code == 404


def test_get_nonexistent_task(client: TestClient):
    """Verify that a missing task returns HTTP 404."""

    response = client.get("/api/v1/tasks/999999")

    assert response.status_code == 404


def test_request_task_deletion(client: TestClient):
    """Verify that requesting task deletion creates a pending confirmation."""

    create_response = client.post(
        "/api/v1/tasks",
        json={"title": "Task awaiting deletion"},
    )

    task_id = create_response.json()["data"]["id"]

    response = client.post(
        f"/api/v1/tasks/{task_id}/request-deletion",
    )

    assert response.status_code == 202

    data = response.json()

    assert data["success"] is True
    assert data["data"]["status"] == "pending"
    assert data["data"]["action_id"]

    # Verify that requesting deletion does not delete the task.
    get_response = client.get(f"/api/v1/tasks/{task_id}")

    assert get_response.status_code == 200
    assert get_response.json()["data"]["id"] == task_id
