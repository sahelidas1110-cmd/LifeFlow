from fastapi.testclient import TestClient


def test_create_note(client: TestClient):
    """Verify that a note can be created."""

    response = client.post(
        "/api/v1/notes",
        json={
            "title": "LifeFlow project ideas",
            "content": "Build an AI-powered productivity assistant.",
            "category": "Projects",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["success"] is True
    assert data["data"]["title"] == "LifeFlow project ideas"
    assert data["data"]["content"] == ("Build an AI-powered productivity assistant.")
    assert data["data"]["category"] == "Projects"


def test_get_note(client: TestClient):
    """Verify that an existing note can be retrieved."""

    create_response = client.post(
        "/api/v1/notes",
        json={
            "title": "Test note",
            "content": "This is a test note.",
        },
    )

    note_id = create_response.json()["data"]["id"]

    response = client.get(f"/api/v1/notes/{note_id}")

    assert response.status_code == 200
    assert response.json()["data"]["id"] == note_id


def test_get_all_notes(client: TestClient):
    """Verify that all notes can be retrieved."""

    client.post(
        "/api/v1/notes",
        json={"title": "First note", "content": "First content"},
    )

    client.post(
        "/api/v1/notes",
        json={"title": "Second note", "content": "Second content"},
    )

    response = client.get("/api/v1/notes")

    assert response.status_code == 200
    assert len(response.json()["data"]) == 2


def test_update_note(client: TestClient):
    """Verify that an existing note can be updated."""

    create_response = client.post(
        "/api/v1/notes",
        json={
            "title": "Original title",
            "content": "Original content",
        },
    )

    note_id = create_response.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/notes/{note_id}",
        json={"title": "Updated title"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["title"] == "Updated title"
    assert response.json()["data"]["content"] == "Original content"


def test_delete_note(client: TestClient):
    """Verify that an existing note can be deleted."""

    create_response = client.post(
        "/api/v1/notes",
        json={
            "title": "Note to delete",
            "content": "Temporary content",
        },
    )

    note_id = create_response.json()["data"]["id"]

    response = client.delete(f"/api/v1/notes/{note_id}")

    assert response.status_code == 200
    assert response.json()["success"] is True

    get_response = client.get(f"/api/v1/notes/{note_id}")

    assert get_response.status_code == 404


def test_get_nonexistent_note(client: TestClient):
    """Verify that a missing note returns HTTP 404."""

    response = client.get("/api/v1/notes/999999")

    assert response.status_code == 404


def test_search_notes_by_title(client: TestClient):
    """Verify case-insensitive partial matching in note titles."""

    client.post(
        "/api/v1/notes",
        json={
            "title": "LifeFlow project ideas",
            "content": "Productivity application.",
        },
    )

    response = client.get(
        "/api/v1/notes/search",
        params={"query": "lifeflow"},
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["title"] == "LifeFlow project ideas"


def test_search_notes_by_content(client: TestClient):
    """Verify partial matching in note content."""

    client.post(
        "/api/v1/notes",
        json={
            "title": "Project notes",
            "content": "Building an intelligent productivity assistant.",
        },
    )

    response = client.get(
        "/api/v1/notes/search",
        params={"query": "INTELLIGENT"},
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1


def test_search_notes_with_empty_query(client: TestClient):
    """Verify that an empty search query is rejected."""

    response = client.get(
        "/api/v1/notes/search",
        params={"query": "   "},
    )

    assert response.status_code == 422


def test_get_notes_with_pagination(client: TestClient):
    """Verify that notes can be retrieved using pagination."""

    for index in range(5):
        client.post(
            "/api/v1/notes",
            json={
                "title": f"Note {index + 1}",
                "content": f"Content {index + 1}",
            },
        )

    response = client.get(
        "/api/v1/notes",
        params={"skip": 0, "limit": 2},
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 2


def test_get_notes_with_skip(client: TestClient):
    """Verify that the requested number of notes can be skipped."""

    for index in range(5):
        client.post(
            "/api/v1/notes",
            json={
                "title": f"Note {index + 1}",
                "content": f"Content {index + 1}",
            },
        )

    response = client.get(
        "/api/v1/notes",
        params={"skip": 2, "limit": 2},
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 2


def test_get_notes_with_invalid_limit(client: TestClient):
    """Verify that an invalid pagination limit is rejected."""

    response = client.get(
        "/api/v1/notes",
        params={"skip": 0, "limit": 101},
    )

    assert response.status_code == 422


def test_request_note_deletion(client: TestClient):
    """Verify that requesting note deletion creates a pending confirmation."""

    create_response = client.post(
        "/api/v1/notes",
        json={
            "title": "Note awaiting deletion",
            "content": "This note should remain until confirmation.",
        },
    )

    note_id = create_response.json()["data"]["id"]

    response = client.post(
        f"/api/v1/notes/{note_id}/request-deletion",
    )

    assert response.status_code == 202

    data = response.json()

    assert data["success"] is True
    assert data["data"]["status"] == "pending"
    assert data["data"]["action_id"]

    # Verify that requesting deletion does not delete the note.
    get_response = client.get(f"/api/v1/notes/{note_id}")

    assert get_response.status_code == 200
    assert get_response.json()["data"]["id"] == note_id
