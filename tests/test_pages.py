"""Tests for the HTML pages built from Jinja2 templates."""

from tests.helpers import logout, new_notebook, register


def test_pages_require_login(client):
    """Every private page sends an anonymous visitor to /login."""
    for path in ("/", "/notes", "/notebooks", "/notes/new", "/notes/1"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303, path
        assert response.headers["location"] == "/login"


def test_login_and_register_pages_are_public(client):
    """The two account forms open without a session."""
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200
    assert "Log in" in client.get("/login").text


def test_html_notebook_and_note_crud(client):
    """A record can be added, viewed, edited and deleted in the browser."""
    register(client)
    created = client.post(
        "/notebooks", data={"name": "Personal"}, follow_redirects=False
    )
    assert created.status_code == 303
    notebook_id = client.get("/api/notebooks").json()[0]["id"]

    created = client.post(
        "/notes/new",
        data={
            "title": "My note",
            "text": "hello world",
            "notebook_id": str(notebook_id),
        },
        follow_redirects=False,
    )
    assert created.status_code == 303
    note_id = int(created.headers["location"].rstrip("/").split("/")[-1])

    page = client.get(f"/notes/{note_id}")
    assert page.status_code == 200
    assert "My note" in page.text
    assert "hello world" in page.text

    assert "My note" in client.get("/notes?q=hello").text

    edited = client.post(
        f"/notes/{note_id}/edit",
        data={
            "title": "Edited note",
            "text": "new body",
            "notebook_id": str(notebook_id),
        },
        follow_redirects=False,
    )
    assert edited.status_code == 303
    assert "Edited note" in client.get(f"/notes/{note_id}").text

    deleted = client.post(
        f"/notes/{note_id}/delete", follow_redirects=False
    )
    assert deleted.status_code == 303
    assert client.get(f"/notes/{note_id}").status_code == 404


def test_notebook_page_shows_notes_and_filter(client):
    """The list page filters notes by notebook."""
    register(client)
    work = new_notebook(client, "Work")
    other = new_notebook(client, "Other")
    client.post(
        "/notes/new",
        data={"title": "In work", "text": "", "notebook_id": str(work["id"])},
        follow_redirects=False,
    )
    page = client.get(f"/notes?notebook_id={work['id']}")
    assert "In work" in page.text
    assert f"value=\"{work['id']}\"" in page.text


def test_missing_page_returns_404(client):
    """A note that does not exist shows a friendly 404 page."""
    register(client)
    response = client.get("/notes/9999")
    assert response.status_code == 404
    assert "Not found" in response.text


def test_other_users_note_page_is_404(client):
    """Another account's note is not visible in the browser either."""
    register(client)
    notebook = new_notebook(client)
    client.post(
        "/notes/new",
        data={
            "title": "Private",
            "text": "secret",
            "notebook_id": str(notebook["id"]),
        },
        follow_redirects=False,
    )
    note_id = client.get("/api/notes").json()[0]["id"]
    logout(client)
    register(client, "bob", "another123")
    assert client.get(f"/notes/{note_id}").status_code == 404
