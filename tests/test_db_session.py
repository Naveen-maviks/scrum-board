from unittest.mock import MagicMock

from sqlalchemy import text
from sqlalchemy.orm import Session

import app.db.session as session_module
from app.db.session import engine, get_db


def test_engine_can_connect():
    with engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


def test_get_db_yields_session():
    gen = get_db()
    db = next(gen)
    try:
        assert isinstance(db, Session)
    finally:
        gen.close()


def test_get_db_closes_session(monkeypatch):
    fake_session = MagicMock()
    monkeypatch.setattr(session_module, "SessionLocal", lambda: fake_session)

    gen = session_module.get_db()
    next(gen)
    gen.close()  # finishes the generator, which runs the finally block

    fake_session.close.assert_called_once()