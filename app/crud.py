"""Data access helpers for notes."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Note


def list_notes(db: Session, query: str = "") -> list[Note]:
    """Return notes, optionally filtered by a title/body search."""
    stmt = select(Note).order_by(Note.created_at.desc(), Note.id.desc())
    if query:
        pattern = f"%{query}%"
        stmt = stmt.where(
            or_(Note.title.ilike(pattern), Note.text.ilike(pattern))
        )
    return list(db.scalars(stmt))


def get_note(db: Session, note_id: int) -> Note | None:
    """Look up one note by its primary key."""
    return db.get(Note, note_id)


def create_note(db: Session, title: str, text: str) -> Note:
    """Insert and return a new note."""
    note = Note(title=title, text=text)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def update_note(db: Session, note: Note, title: str, text: str) -> Note:
    """Change the title and body of an existing note."""
    note.title = title
    note.text = text
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note: Note) -> None:
    """Remove a note permanently."""
    db.delete(note)
    db.commit()
