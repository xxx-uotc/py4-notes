"""Data access helpers for notebooks and notes."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Note, Notebook


def list_notebooks(db: Session) -> list[Notebook]:
    """Return all notebooks in name order."""
    return list(db.scalars(select(Notebook).order_by(Notebook.name)))


def get_notebook(db: Session, notebook_id: int) -> Notebook | None:
    """Look up one notebook by its primary key."""
    return db.get(Notebook, notebook_id)


def create_notebook(db: Session, name: str) -> Notebook:
    """Insert and return a new notebook."""
    notebook = Notebook(name=name)
    db.add(notebook)
    db.commit()
    db.refresh(notebook)
    return notebook


def rename_notebook(db: Session, notebook: Notebook, name: str) -> Notebook:
    """Change the name of an existing notebook."""
    notebook.name = name
    db.commit()
    db.refresh(notebook)
    return notebook


def delete_notebook(db: Session, notebook: Notebook) -> None:
    """Delete a notebook; its notes go with it (no orphans)."""
    db.delete(notebook)
    db.commit()


def list_notes(
    db: Session, query: str = "", notebook_id: int | None = None
) -> list[Note]:
    """Return notes, optionally filtered by search and notebook."""
    stmt = select(Note).order_by(Note.updated_at.desc(), Note.id.desc())
    if notebook_id is not None:
        stmt = stmt.where(Note.notebook_id == notebook_id)
    if query:
        pattern = f"%{query}%"
        stmt = stmt.where(
            or_(Note.title.ilike(pattern), Note.text.ilike(pattern))
        )
    return list(db.scalars(stmt))


def get_note(db: Session, note_id: int) -> Note | None:
    """Look up one note by its primary key."""
    return db.get(Note, note_id)


def create_note(
    db: Session, title: str, text: str, notebook_id: int
) -> Note:
    """Insert and return a new note inside a notebook."""
    note = Note(title=title.strip(), text=text, notebook_id=notebook_id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def update_note(
    db: Session, note: Note, title: str, text: str, notebook_id: int
) -> Note:
    """Change the title, body and notebook of an existing note."""
    note.title = title.strip()
    note.text = text
    note.notebook_id = notebook_id
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note: Note) -> None:
    """Remove a note permanently."""
    db.delete(note)
    db.commit()
