"""Data access functions.

Every query is scoped to a user id: a record belonging to somebody
else is simply not found, which is how account isolation is enforced.
"""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import schemas
from app.models import Note, Notebook, User


def create_user(db: Session, username: str, password_hash: str) -> User:
    """Insert a new account with an already hashed password."""
    user = User(username=username, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, user_id: int) -> User | None:
    """Return an account by its primary key."""
    return db.get(User, user_id)


def get_user_by_name(db: Session, username: str) -> User | None:
    """Return an account by its unique name."""
    return db.scalar(select(User).where(User.username == username))


def list_notebooks(db: Session, user_id: int) -> list[Notebook]:
    """Return the user's notebooks ordered by name."""
    statement = (
        select(Notebook)
        .where(Notebook.user_id == user_id)
        .order_by(Notebook.name, Notebook.id)
    )
    return list(db.scalars(statement))


def get_notebook(
    db: Session, user_id: int, notebook_id: int
) -> Notebook | None:
    """Return one of the user's notebooks, or None."""
    return db.scalar(
        select(Notebook).where(
            Notebook.id == notebook_id, Notebook.user_id == user_id
        )
    )


def create_notebook(db: Session, user_id: int, name: str) -> Notebook:
    """Create a notebook owned by the user."""
    notebook = Notebook(name=name.strip(), user_id=user_id)
    db.add(notebook)
    db.commit()
    db.refresh(notebook)
    return notebook


def rename_notebook(
    db: Session, notebook: Notebook, name: str
) -> Notebook:
    """Change a notebook's name."""
    notebook.name = name.strip()
    db.commit()
    db.refresh(notebook)
    return notebook


def delete_notebook(db: Session, notebook: Notebook) -> None:
    """Delete a notebook and, through the relationship, all its notes."""
    db.delete(notebook)
    db.commit()


def list_notes(
    db: Session,
    user_id: int,
    query: str = "",
    notebook_id: int | None = None,
    favorite: bool | None = None,
) -> list[Note]:
    """Return the user's notes, optionally filtered and searched."""
    statement = select(Note).where(Note.user_id == user_id)
    if notebook_id is not None:
        statement = statement.where(Note.notebook_id == notebook_id)
    if favorite is not None:
        statement = statement.where(Note.favorite == favorite)
    text = query.strip()
    if text:
        pattern = f"%{text}%"
        statement = statement.where(
            or_(Note.title.ilike(pattern), Note.text.ilike(pattern))
        )
    statement = statement.order_by(
        Note.pinned.desc(), Note.updated_at.desc(), Note.id.desc()
    )
    return list(db.scalars(statement))


def get_note(db: Session, user_id: int, note_id: int) -> Note | None:
    """Return one of the user's notes, or None."""
    return db.scalar(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )


def create_note(
    db: Session, user_id: int, data: schemas.NoteCreate
) -> Note | None:
    """Create a note; return None when the notebook is not the user's."""
    if get_notebook(db, user_id, data.notebook_id) is None:
        return None
    note = Note(
        title=data.title.strip(),
        text=data.text,
        notebook_id=data.notebook_id,
        user_id=user_id,
        pinned=data.pinned,
        favorite=data.favorite,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def update_note(
    db: Session, note: Note, data: schemas.NoteUpdate
) -> Note | None:
    """Apply a partial update; return None for a foreign notebook."""
    if data.notebook_id is not None:
        if get_notebook(db, note.user_id, data.notebook_id) is None:
            return None
        note.notebook_id = data.notebook_id
    if data.title is not None:
        note.title = data.title.strip()
    if data.text is not None:
        note.text = data.text
    if data.pinned is not None:
        note.pinned = data.pinned
    if data.favorite is not None:
        note.favorite = data.favorite
    db.commit()
    db.refresh(note)
    return note


def toggle_note_flag(db: Session, note: Note, field: str) -> Note:
    """Flip the ``pinned`` or ``favorite`` flag of a note."""
    if field == "pinned":
        note.pinned = not note.pinned
    else:
        note.favorite = not note.favorite
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note: Note) -> None:
    """Delete a note."""
    db.delete(note)
    db.commit()
