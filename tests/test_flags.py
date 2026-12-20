"""Tests for the pinned and favorite flags on notes."""

from tests.helpers import logout, new_notebook, register


def make_note(client, notebook_id, title="A note", **extra):
    """Create a note through the API and return its JSON body."""
    payload = {"title": title, "notebook_id": notebook_id, **extra}
    response = client.post("/api/notes", json=payload)
    assert response.status_code == 201
    return response.json()


def test_notes_start_without_flags(client):
    register(client)
    notebook = new_notebook(client)
    note = make_note(client, notebook["id"])
    assert note["pinned"] is False
    assert note["favorite"] is False
    again = client.get(f"/api/notes/{note['id']}").json()
    assert again["pinned"] is False and again["favorite"] is False


def test_create_accepts_flags(client):
    register(client)
    notebook = new_notebook(client)
    note = make_note(
        client, notebook["id"], pinned=True, favorite=True
    )
    assert note["pinned"] is True
    assert note["favorite"] is True


def test_patch_updates_flags_independently(client):
    register(client)
    notebook = new_notebook(client)
    note = make_note(client, notebook["id"])
    response = client.patch(
        f"/api/notes/{note['id']}", json={"pinned": True}
    )
    assert response.status_code == 200
    assert response.json()["pinned"] is True
    assert response.json()["favorite"] is False
    response = client.patch(
        f"/api/notes/{note['id']}", json={"favorite": True}
    )
    assert response.json()["pinned"] is True
    assert response.json()["favorite"] is True
    response = client.patch(
        f"/api/notes/{note['id']}", json={"pinned": False}
    )
    assert response.json()["pinned"] is False
    assert response.json()["favorite"] is True


def test_favorite_filter_on_api(client):
    register(client)
    notebook = new_notebook(client)
    make_note(client, notebook["id"], "Plain")
    make_note(client, notebook["id"], "Starred", favorite=True)
    favorites = client.get("/api/notes?favorite=true").json()
    assert [n["title"] for n in favorites] == ["Starred"]
    others = client.get("/api/notes?favorite=false").json()
    assert [n["title"] for n in others] == ["Plain"]
    assert client.get("/api/notes?favorite=maybe").status_code == 422


def test_pinned_notes_are_listed_first(client):
    register(client)
    notebook = new_notebook(client)
    old = make_note(client, notebook["id"], "Old")
    make_note(client, notebook["id"], "Middle")
    make_note(client, notebook["id"], "Newest")
    client.patch(f"/api/notes/{old['id']}", json={"pinned": True})
    titles = [n["title"] for n in client.get("/api/notes").json()]
    assert titles == ["Old", "Newest", "Middle"]
    response = client.patch(
        f"/api/notes/{old['id']}", json={"pinned": False}
    )
    assert response.json()["pinned"] is False


def test_html_toggle_routes(client):
    register(client)
    notebook = new_notebook(client)
    note = make_note(client, notebook["id"])
    response = client.post(
        f"/notes/{note['id']}/pin", follow_redirects=False
    )
    assert response.status_code == 303
    assert client.get(f"/api/notes/{note['id']}").json()["pinned"] is True
    page = client.get(f"/notes/{note['id']}")
    assert "★ Pinned" in page.text
    client.post(f"/notes/{note['id']}/favorite", follow_redirects=False)
    assert client.get(f"/api/notes/{note['id']}").json()["favorite"] is True
    assert client.post(
        f"/notes/99999/pin", follow_redirects=False
    ).status_code == 404


def test_html_form_checkboxes(client):
    register(client)
    notebook = new_notebook(client)
    response = client.post(
        "/notes/new",
        data={
            "title": "From the form",
            "text": "body",
            "notebook_id": notebook["id"],
            "pinned": "1",
            "favorite": "1",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    note = client.get("/api/notes").json()[0]
    assert note["pinned"] is True and note["favorite"] is True
    edit = client.get(f"/notes/{note['id']}/edit")
    assert "checked" in edit.text
    client.post(
        f"/notes/{note['id']}/edit",
        data={
            "title": "From the form",
            "text": "body",
            "notebook_id": notebook["id"],
        },
        follow_redirects=False,
    )
    changed = client.get(f"/api/notes/{note['id']}").json()
    assert changed["pinned"] is False and changed["favorite"] is False


def test_favorites_page_only_shows_favorites(client):
    register(client)
    notebook = new_notebook(client)
    make_note(client, notebook["id"], "Plain")
    make_note(client, notebook["id"], "Starred", favorite=True)
    page = client.get("/notes?favorites=1")
    assert page.status_code == 200
    assert "Starred" in page.text
    assert "Plain" not in page.text
    assert "Favorites" in page.text


def test_foreign_note_cannot_be_flagged(client):
    register(client)
    notebook = new_notebook(client)
    note = make_note(client, notebook["id"])
    logout(client)
    register(client, "other", "otherpass1")
    assert client.post(
        f"/notes/{note['id']}/pin", follow_redirects=False
    ).status_code == 404
    assert client.patch(
        f"/api/notes/{note['id']}", json={"favorite": True}
    ).status_code == 404
    assert client.get("/api/notes").json() == []


def test_openapi_documents_flags(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    properties = schemas["NoteOut"]["properties"]
    assert "pinned" in properties
    assert "favorite" in properties
    assert "pinned" in schemas["NoteUpdate"]["properties"]


def test_old_database_gets_new_columns(tmp_path):
    """An existing notes table is upgraded, not rebuilt."""
    from sqlalchemy import create_engine

    from app.db import init_db, make_engine

    url = f"sqlite:///{tmp_path / 'old.db'}"
    old = create_engine(url)
    with old.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE notes (id INTEGER PRIMARY KEY, "
            "title VARCHAR(150) NOT NULL, text TEXT NOT NULL, "
            "notebook_id INTEGER NOT NULL, user_id INTEGER NOT NULL, "
            "created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
        )
        connection.exec_driver_sql(
            "INSERT INTO notes (id, title, text, notebook_id, user_id, "
            "created_at, updated_at) VALUES (1, 'Old', '', 1, 1, "
            "'2026-01-01 00:00:00', '2026-01-01 00:00:00')"
        )
    old.dispose()
    engine = make_engine(url)
    init_db(engine)
    with engine.connect() as connection:
        columns = {
            row[1] for row in connection.exec_driver_sql(
                "PRAGMA table_info(notes)"
            )
        }
        assert "pinned" in columns and "favorite" in columns
        row = connection.exec_driver_sql(
            "SELECT pinned, favorite FROM notes WHERE id = 1"
        ).first()
        assert tuple(row) == (0, 0)
    engine.dispose()
