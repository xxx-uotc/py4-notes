"""SQLAlchemy tables for the Notes service.

Three related entities: a User owns Notebooks, a Notebook owns Notes,
and every Notebook and Note also carries its owner's id so that all
queries can be filtered by user without a join.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Common declarative base for every table."""


class User(Base):
    """A registered account. Passwords are stored only as a hash."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False
    )

    notebooks: Mapped[list["Notebook"]] = relationship(
        back_populates="owner", passive_deletes=True
    )
    notes: Mapped[list["Note"]] = relationship(
        back_populates="owner", passive_deletes=True
    )


class Notebook(Base):
    """A named folder that groups a user's notes."""

    __tablename__ = "notebooks"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="notebooks")
    notes: Mapped[list["Note"]] = relationship(
        back_populates="notebook", cascade="all, delete-orphan"
    )


class Note(Base):
    """A note with a title and text, kept in exactly one notebook."""

    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notebook_id: Mapped[int] = mapped_column(
        ForeignKey("notebooks.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, nullable=False
    )
    pinned: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    favorite: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    notebook: Mapped["Notebook"] = relationship(back_populates="notes")
    owner: Mapped["User"] = relationship(back_populates="notes")
