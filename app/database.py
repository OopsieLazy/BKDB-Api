"""Database plumbing shared by every route and script.

Three things live here:
  engine       - knows how to connect to the database (created once)
  SessionLocal - factory that makes short-lived database sessions
  get_db()     - gives each request its own session and always closes it

SQLite ignores foreign keys unless every connection switches them on, so the
connect hook below does that for both the API and the legacy migration script.
"""

import sqlite3
from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

_is_sqlite = settings.database_url.startswith("sqlite")

engine = create_engine(
    settings.database_url,
    # FastAPI runs normal `def` endpoints in a thread pool. SQLite normally
    # refuses connections used from another thread; this is the same switch
    # the original main.py used, kept deliberately.
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Turn on foreign key checks for every new SQLite connection.

    FOREIGN KEY ... REFERENCES ... in CREATE TABLE only *declares* the rule.
    SQLite starts every new connection with enforcement off, and the setting is
    not stored in the .db file. Without this hook, a book could point at a
    Dewey division that does not exist and the database would accept it.
    """
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()


# expire_on_commit=False keeps objects readable after commit() (handy when
# FastAPI turns them into JSON afterwards). autoflush=False means we choose
# when pending changes are sent to the database.
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class in models.py inherits from this base."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that opens a session per request and closes it.

    Code before `yield` runs before the endpoint; the `finally` block runs
    afterwards even if the endpoint raises, so connections never leak.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
