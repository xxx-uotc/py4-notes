"""Authentication for pages and for the JSON API.

The site and /api share the same signed session cookie: log in once on
the website, then calls from /docs and from scripts carry the cookie.
"""

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app import crud
from app.db import get_db
from app.models import User
from app.security import MIN_PASSWORD_LENGTH, hash_password, verify_password

MAX_NAME_LENGTH = 50


class LoginRequired(Exception):
    """Raised by page dependencies when nobody is logged in."""


def session_user(request: Request, db: Session) -> User | None:
    """Return the account stored in the session, if still valid."""
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    user = crud.get_user(db, user_id)
    if user is None:
        request.session.clear()
    return user


def page_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """Page dependency: ask the browser to log in when needed."""
    user = session_user(request, db)
    if user is None:
        raise LoginRequired()
    return user


def api_user(request: Request, db: Session = Depends(get_db)) -> User:
    """API dependency: unauthenticated calls get a 401 response."""
    user = session_user(request, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return user


def register_user(
    db: Session, username: str, password: str
) -> tuple[User | None, str | None]:
    """Validate and create an account; return (user, error message)."""
    name = username.strip()
    if not name or len(name) > MAX_NAME_LENGTH:
        return None, f"Name must be 1 to {MAX_NAME_LENGTH} characters."
    if len(password) < MIN_PASSWORD_LENGTH:
        return None, (
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )
    if crud.get_user_by_name(db, name) is not None:
        return None, "This name is already taken."
    user = crud.create_user(db, name, hash_password(password))
    return user, None


def check_login(db: Session, username: str, password: str) -> User | None:
    """Return the account only when both name and password match."""
    user = crud.get_user_by_name(db, username.strip())
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


def log_in(request: Request, user: User) -> None:
    """Remember the account in the session."""
    request.session["user_id"] = user.id
    request.session["username"] = user.username


def log_out(request: Request) -> None:
    """Forget the account."""
    request.session.clear()
