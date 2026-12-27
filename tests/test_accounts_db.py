"""Tests for the accounts database layer and migration."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from web.config import DATABASE_URL
from web.db import Base, create_engine_for, get_db, make_session_factory
from web.models import User, UserSession

ROOT = Path(__file__).resolve().parent.parent


def _alembic_config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def _upgrade(url: str) -> None:
    command.upgrade(_alembic_config(url), "head")


def _user(email: str = "one@example.com") -> User:
    return User(email=email, password_hash="not-a-real-hash")


def _session(user_id: str, token_hash: str = "a" * 64) -> UserSession:
    now = datetime.now(timezone.utc)
    return UserSession(
        token_hash=token_hash,
        user_id=user_id,
        created_at=now,
        expires_at=now + timedelta(days=30),
    )


def test_migration_creates_tables_and_downgrade_removes_them(tmp_path):
    url = f"sqlite:///{tmp_path / 'accounts.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        names = set(inspect(engine).get_table_names())
        assert {"users", "sessions", "alembic_version"} <= names

        command.downgrade(_alembic_config(url), "base")
        names = set(inspect(engine).get_table_names())
        assert "users" not in names
        assert "sessions" not in names
    finally:
        engine.dispose()


def test_models_match_migration_schema(tmp_path):
    url = f"sqlite:///{tmp_path / 'drift.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        with engine.connect() as conn:
            context = MigrationContext.configure(
                conn, opts={"compare_type": True}
            )
            diffs = compare_metadata(context, Base.metadata)
        assert diffs == []
    finally:
        engine.dispose()


def test_email_must_be_unique(tmp_path):
    url = f"sqlite:///{tmp_path / 'unique.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        factory = make_session_factory(engine)
        with factory() as db:
            db.add(_user("same@example.com"))
            db.commit()
        with factory() as db:
            db.add(_user("same@example.com"))
            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        engine.dispose()


def test_deleting_user_deletes_its_sessions(tmp_path):
    url = f"sqlite:///{tmp_path / 'cascade.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        factory = make_session_factory(engine)
        with factory() as db:
            user = _user()
            db.add(user)
            db.flush()
            db.add(_session(user.id))
            db.commit()
            user_id = user.id

        with factory() as db:
            user = db.get(User, user_id)
            db.delete(user)
            db.commit()
        with factory() as db:
            left = db.scalars(
                select(UserSession).where(UserSession.user_id == user_id)
            ).all()
            assert left == []
    finally:
        engine.dispose()


def test_foreign_keys_are_enforced(tmp_path):
    url = f"sqlite:///{tmp_path / 'fk.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        factory = make_session_factory(engine)
        with factory() as db:
            db.add(_session("missing-user"))
            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        engine.dispose()


def test_text_is_never_stored_as_password_column_name_only(tmp_path):
    # The users table must hold a hash column, not a plain password column.
    url = f"sqlite:///{tmp_path / 'cols.sqlite'}"
    _upgrade(url)
    engine = create_engine_for(url)
    try:
        columns = {c["name"] for c in inspect(engine).get_columns("users")}
        assert columns == {"id", "email", "password_hash", "created_at"}
        session_columns = {c["name"] for c in inspect(engine).get_columns("sessions")}
        assert "token" not in session_columns
        assert "token_hash" in session_columns
    finally:
        engine.dispose()


def test_create_engine_creates_parent_folder(tmp_path):
    db_file = tmp_path / "nested" / "folder" / "app.sqlite"
    engine = create_engine_for(f"sqlite:///{db_file}")
    try:
        assert db_file.parent.is_dir()
        with engine.connect():
            pass
        assert db_file.exists()
    finally:
        engine.dispose()


def test_get_db_yields_and_closes():
    db_gen = get_db()
    db = next(db_gen)
    assert db is not None
    db_gen.close()


def test_default_database_url_is_local_sqlite():
    assert DATABASE_URL.startswith("sqlite:///")
    assert Path(DATABASE_URL[len("sqlite:///"):]).name == "app.sqlite"
