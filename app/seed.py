"""Demo data added when the database is empty."""

import os

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import crud
from app.db import SessionLocal
from app.models import User
from app.schemas import NoteCreate
from app.security import hash_password

DEMO_USERNAME = os.environ.get("DEMO_USERNAME", "demo")

# Public demonstration account only, never a real credential. Set
# DEMO_PASSWORD in the environment to choose a different one.
PUBLIC_DEMO_PASSWORD = "demo1234"


def demo_password() -> str:
    """Return the demo password from the environment, or the public one."""
    return os.environ.get("DEMO_PASSWORD", PUBLIC_DEMO_PASSWORD)


def seed_demo(session: Session | None = None) -> None:
    """Create a demo account with two notebooks and a few notes."""
    own_session = session is None
    db = session or SessionLocal()
    try:
        if db.scalar(select(func.count()).select_from(User)):
            return
        user = crud.create_user(
            db, DEMO_USERNAME, hash_password(demo_password())
        )
        personal = crud.create_notebook(db, user.id, "Personal")
        study = crud.create_notebook(db, user.id, "Study")
        crud.create_note(
            db,
            user.id,
            NoteCreate(
                title="Welcome to Notes",
                text="This is a demo note. Create your own account to keep "
                     "your notes private.",
                notebook_id=personal.id,
            ),
        )
        crud.create_note(
            db,
            user.id,
            NoteCreate(
                title="Shopping list",
                text="Milk, bread, coffee",
                notebook_id=personal.id,
            ),
        )
        crud.create_note(
            db,
            user.id,
            NoteCreate(
                title="FastAPI and Jinja2",
                text="Templates live in app/templates and the data is in "
                     "SQLite. The JSON API starts with /api.",
                notebook_id=study.id,
            ),
        )
    finally:
        if own_session:
            db.close()
