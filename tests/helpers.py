"""Small helpers for tests that need an authenticated client."""

USERNAME = "alice"
PASSWORD = "secret123"


def register(client, username=USERNAME, password=PASSWORD):
    """Create an account through the HTML form."""
    return client.post(
        "/register",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


def login(client, username=USERNAME, password=PASSWORD):
    """Log in through the HTML form."""
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


def logout(client):
    """Close the current session."""
    return client.post("/logout", follow_redirects=False)


def new_notebook(client, name="Work"):
    """Create a notebook through the API and return its JSON body."""
    response = client.post("/api/notebooks", json={"name": name})
    assert response.status_code == 201
    return response.json()


def new_note(client, notebook_id, title="First note", text="Some text"):
    """Create a note through the API and return its JSON body."""
    response = client.post(
        "/api/notes",
        json={"title": title, "text": text, "notebook_id": notebook_id},
    )
    assert response.status_code == 201
    return response.json()
