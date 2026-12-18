"""Tests for registration, login and session handling."""

from app.main import app
from app.models import User
from app.security import verify_password
from tests.helpers import PASSWORD, USERNAME, login, logout, register


def test_registration_creates_account(client):
    """A new account is created and immediately signed in."""
    response = register(client)
    assert response.status_code == 303
    assert response.headers["location"] == "/notes"
    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.json()["username"] == USERNAME


def test_duplicate_name_shows_error(client):
    """A name that is already taken is reported on the page."""
    register(client)
    logout(client)
    response = client.post(
        "/register",
        data={"username": USERNAME, "password": PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "already taken" in response.text


def test_short_password_shows_error(client):
    """Passwords shorter than six characters are refused."""
    response = client.post(
        "/register",
        data={"username": "bob", "password": "123"},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "at least 6" in response.text


def test_password_is_stored_only_as_a_hash(client):
    """The user row keeps a salted hash, never the plain password."""
    register(client)
    session = app.state.test_session_factory()
    try:
        user = session.get(User, 1)
        assert user is not None
        assert user.password_hash != PASSWORD
        assert PASSWORD not in user.password_hash
        assert user.password_hash.startswith("pbkdf2_sha256$")
        assert verify_password(PASSWORD, user.password_hash)
        assert not verify_password("wrong", user.password_hash)
    finally:
        session.close()


def test_login_with_wrong_password_shows_error(client):
    """A wrong password is reported on the login page."""
    register(client)
    logout(client)
    response = client.post(
        "/login",
        data={"username": USERNAME, "password": "not-the-password"},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "Wrong name or password" in response.text


def test_login_with_unknown_name_shows_error(client):
    """An unknown name is reported on the login page."""
    response = client.post(
        "/login",
        data={"username": "ghost", "password": PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 200
    assert "Wrong name or password" in response.text


def test_logout_clears_the_session(client):
    """After logging out, the API refuses requests again."""
    register(client)
    assert client.get("/api/me").status_code == 200
    logout(client)
    assert client.get("/api/me").status_code == 401


def test_login_after_logout_works(client):
    """The same account can log in again after logging out."""
    register(client)
    logout(client)
    response = login(client)
    assert response.status_code == 303
    assert client.get("/api/me").status_code == 200
