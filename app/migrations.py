"""Run Alembic migrations at startup, including pre-Alembic databases.

M1 databases were created directly from SQLAlchemy models (or the legacy
migration script) and have no `alembic_version` table. Those are detected and
stamped at the matching revision before upgrading, so existing libraries keep
their books while gaining new columns.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect

from app.config import settings
from app.database import engine

ROOT = Path(__file__).resolve().parents[1]
M25_COLUMNS = {"isbn_10", "isbn_13", "cover_url"}


def run_migrations() -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

    with engine.connect() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        current_revision = MigrationContext.configure(connection).get_current_revision()
        book_columns = (
            {column["name"] for column in inspector.get_columns("books")}
            if "books" in tables
            else set()
        )

    if current_revision is None and "books" in tables:
        if M25_COLUMNS <= book_columns and "isbn_lookup_cache" in tables:
            command.stamp(config, "head")
        else:
            command.stamp(config, "0001_baseline")

    command.upgrade(config, "head")
