"""Tests for the JSON API: methods and meaningful status codes."""

from tests.helpers import new_note, new_notebook, register


def test_api_requires_login(client):
    """Calls to /api without a session return 401."""
    for path in ("/api/me", "/api/notebooks", "/api/notes"):
        assert client.get(path).status_code == 401


def test_docs_and_openapi_are_available(client):
    """Swagger UI at /docs and the schema at /openapi.json work."""
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert "/api/notes" in schema.json()["paths"]


def test_notebook_api_status_codes(client):
    """POST 201, GET 200, PATCH 200, DELETE 204, then 404."""
    register(client)
    created = client.post("/api/notebooks", json={"name": "Study"})
    assert created.status_code == 201
    notebook_id = created.json()["id"]

    assert client.get(f"/api/notebooks/{notebook_id}").status_code == 200
    patched = client.patch(
        f"/api/notebooks/{notebook_id}", json={"name": "Uni"}
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Uni"

    assert client.delete(
        f"/api/notebooks/{notebook_id}"
    ).status_code == 204
    assert client.get(
        f"/api/notebooks/{notebook_id}"
    ).status_code == 404
    assert client.delete(
        f"/api/notebooks/{notebook_id}"
    ).status_code == 404


def test_note_api_status_codes(client):
    """A note can be created, read, patched and deleted."""
    register(client)
    notebook = new_notebook(client)
    created = client.post(
        "/api/notes",
        json={
            "title": "First",
            "text": "body",
            "notebook_id": notebook["id"],
        },
    )
    assert created.status_code == 201
    note = created.json()
    assert note["title"] == "First"

    assert client.get(f"/api/notes/{note['id']}").status_code == 200
    patched = client.patch(
        f"/api/notes/{note['id']}", json={"title": "Changed"}
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Changed"

    assert client.delete(f"/api/notes/{note['id']}").status_code == 204
    assert client.get(f"/api/notes/{note['id']}").status_code == 404


def test_validation_returns_422(client):
    """A missing or empty title is rejected with 422."""
    register(client)
    notebook = new_notebook(client)
    assert client.post(
        "/api/notes", json={"text": "no title",
                            "notebook_id": notebook["id"]}
    ).status_code == 422
    assert client.post(
        "/api/notes", json={"title": "", "text": "",
                            "notebook_id": notebook["id"]}
    ).status_code == 422
    assert client.post(
        "/api/notebooks", json={"name": ""}
    ).status_code == 422


def test_missing_records_return_404(client):
    """Unknown ids give 404 on every API method."""
    register(client)
    assert client.get("/api/notes/9999").status_code == 404
    assert client.patch(
        "/api/notes/9999", json={"title": "x"}
    ).status_code == 404
    assert client.delete("/api/notes/9999").status_code == 404
    assert client.get("/api/notebooks/9999").status_code == 404


def test_deleting_a_notebook_removes_its_notes(client):
    """Deleting the parent leaves no orphaned child records."""
    register(client)
    notebook = new_notebook(client)
    note = new_note(client, notebook["id"])
    assert len(client.get("/api/notes").json()) == 1

    assert client.delete(
        f"/api/notebooks/{notebook['id']}"
    ).status_code == 204
    assert client.get("/api/notes").json() == []
    assert client.get(f"/api/notes/{note['id']}").status_code == 404


def test_search_and_filter(client):
    """?q= searches titles and text; ?notebook_id= filters."""
    register(client)
    work = new_notebook(client, "Work")
    other = new_notebook(client, "Other")
    new_note(client, work["id"], "Meeting", "discuss the roadmap")
    new_note(client, other["id"], "Reading", "finish the book")

    assert len(client.get("/api/notes?q=roadmap").json()) == 1
    assert len(client.get("/api/notes?q=Meeting").json()) == 1
    assert len(client.get("/api/notes?q=nothing-here").json()) == 0
    filtered = client.get(f"/api/notes?notebook_id={work['id']}").json()
    assert len(filtered) == 1
    assert filtered[0]["title"] == "Meeting"
