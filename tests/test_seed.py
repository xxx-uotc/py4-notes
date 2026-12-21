"""Tests for demo data and credentials set through the environment."""

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app import crud
from app.db import init_db, make_engine
from app.models import Note, Notebook, User
from app.seed import PUBLIC_DEMO_PASSWORD, demo_password, seed_demo
from app.security import verify_password


def make_session(tmp_path):
    """Return a fresh engine and session for an isolated test database."""
    engine = make_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    init_db(engine)
    return engine, sessionmaker(
        bind=engine, expire_on_commit=False
    )()


def test_demo_password_defaults_to_public_value(monkeypatch):
    """Without the variable, the public demonstration value is used."""
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    assert demo_password() == PUBLIC_DEMO_PASSWORD


def test_demo_password_comes_from_environment(monkeypatch):
    """The password can be chosen outside the code."""
    monkeypatch.setenv("DEMO_PASSWORD", "chosen-secret")
    assert demo_password() == "chosen-secret"


def test_seed_uses_environment_password(tmp_path, monkeypatch):
    """The demo account hashes the password supplied by the environment."""
    monkeypatch.setenv("DEMO_PASSWORD", "chosen-secret")
    engine, db = make_session(tmp_path)
    try:
        seed_demo(db)
        user = crud.get_user_by_name(db, "demo")
        assert user is not None
        assert user.password_hash != "chosen-secret"
        assert verify_password("chosen-secret", user.password_hash)
        assert not verify_password(
            PUBLIC_DEMO_PASSWORD, user.password_hash
        )
    finally:
        db.close()
        engine.dispose()


def test_seed_adds_demo_records_once(tmp_path, monkeypatch):
    """An empty database gets demo records, and seeding is idempotent."""
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    engine, db = make_session(tmp_path)
    try:
        seed_demo(db)
        seed_demo(db)
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(func.count()).select_from(Notebook)) == 2
        assert db.scalar(select(func.count()).select_from(Note)) == 3
    finally:
        db.close()
        engine.dispose()
