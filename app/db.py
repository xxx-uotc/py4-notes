"""SQLite engine, sessions and schema creation."""

import os
from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import Base

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./notes.db")


def make_engine(url: str = DATABASE_URL) -> Engine:
    """Build an engine; SQLite needs cross-thread use and FK support."""
    options = {}
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    engine = create_engine(url, **options)
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record):
            """Turn on ON DELETE CASCADE for every SQLite connection."""
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = make_engine()
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False
)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped session and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _add_missing_note_flags(target: Engine) -> None:
    """Add newer columns to an older SQLite database, if they are absent.

    ``create_all`` never alters existing tables, so a database created
    by an earlier version of the app needs these two columns added.
    """
    if target.url.get_backend_name() != "sqlite":
        return
    with target.begin() as connection:
        columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(notes)")
        }
        for name in ("pinned", "favorite"):
            if name not in columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE notes ADD COLUMN {name} "
                    "BOOLEAN NOT NULL DEFAULT 0"
                )


def init_db(target: Engine | None = None) -> None:
    """Create the tables that do not exist yet and upgrade old ones."""
    engine_to_use = target or engine
    Base.metadata.create_all(engine_to_use)
    _add_missing_note_flags(engine_to_use)
