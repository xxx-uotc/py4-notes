"""Tests that one account cannot reach another account's data."""

from tests.helpers import logout, new_note, new_notebook, register


def test_second_user_sees_no_foreign_records(client):
    """A new account starts with empty lists."""
    register(client, "alice")
    new_notebook(client, "Alice work")
    logout(client)
    register(client, "bob", "another123")

    assert client.get("/api/notebooks").json() == []
    assert client.get("/api/notes").json() == []


def test_foreign_records_return_404(client):
    """Reading, patching and deleting somebody else's record give 404."""
    register(client, "alice")
    notebook = new_notebook(client)
    note = new_note(client, notebook["id"], "Private", "secret")
    logout(client)
    register(client, "bob", "another123")

    assert client.get(f"/api/notes/{note['id']}").status_code == 404
    assert client.get(
        f"/api/notebooks/{notebook['id']}"
    ).status_code == 404
    assert client.patch(
        f"/api/notes/{note['id']}", json={"title": "hacked"}
    ).status_code == 404
    assert client.delete(f"/api/notes/{note['id']}").status_code == 404


def test_foreign_notebook_cannot_be_used(client):
    """A note cannot be created or moved into another user's notebook."""
    register(client, "alice")
    notebook = new_notebook(client)
    note = new_note(client, notebook["id"])
    logout(client)
    register(client, "bob", "another123")

    response = client.post(
        "/api/notes",
        json={
            "title": "intruder",
            "text": "",
            "notebook_id": notebook["id"],
        },
    )
    assert response.status_code == 404
    assert client.patch(
        f"/api/notes/{note['id']}",
        json={"notebook_id": notebook["id"]},
    ).status_code == 404
    assert client.get("/api/notes").json() == []
