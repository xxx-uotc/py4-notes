"""Test that data stays in SQLite across a restart."""

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app import crud
from app.db import init_db, make_engine
from app.models import Note, Notebook, User
from app.schemas import NoteCreate
from app.security import hash_password


def test_data_survives_a_restart(tmp_path):
    """A second engine on the same file still sees the first one's rows."""
    url = f"sqlite:///{tmp_path / 'persist.db'}"

    first = make_engine(url)
    init_db(first)
    session = sessionmaker(
        bind=first, expire_on_commit=False
    )()
    user = crud.create_user(session, "persist", hash_password("secret123"))
    notebook = crud.create_notebook(session, user.id, "Folder")
    crud.create_note(
        session,
        user.id,
        NoteCreate(
            title="Kept", text="still here", notebook_id=notebook.id
        ),
    )
    session.close()
    first.dispose()

    second = make_engine(url)
    check = sessionmaker(
        bind=second, expire_on_commit=False
    )()
    try:
        assert len(check.scalars(select(User)).all()) == 1
        assert len(check.scalars(select(Notebook)).all()) == 1
        notes = check.scalars(select(Note)).all()
        assert len(notes) == 1
        assert notes[0].title == "Kept"
    finally:
        check.close()
        second.dispose()
