"""M2.5 ISBN metadata, cover URL, and lookup cache.

Revision ID: 0002_isbn_covers
Revises: 0001_baseline
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_isbn_covers"
down_revision: str | None = "0001_baseline"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("books", sa.Column("isbn_10", sa.String(length=10), nullable=True))
    op.add_column("books", sa.Column("isbn_13", sa.String(length=13), nullable=True))
    op.add_column("books", sa.Column("publisher", sa.String(length=200), nullable=True))
    op.add_column("books", sa.Column("page_count", sa.Integer(), nullable=True))
    op.add_column("books", sa.Column("cover_url", sa.String(length=500), nullable=True))
    op.create_index("ix_books_isbn_10", "books", ["isbn_10"])
    op.create_index("ix_books_isbn_13", "books", ["isbn_13"])
    op.create_table(
        "isbn_lookup_cache",
        sa.Column("isbn_13", sa.String(length=13), primary_key=True),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column(
            "fetched_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )


def downgrade() -> None:
    op.drop_table("isbn_lookup_cache")
    op.drop_index("ix_books_isbn_13", table_name="books")
    op.drop_index("ix_books_isbn_10", table_name="books")
    op.drop_column("books", "cover_url")
    op.drop_column("books", "page_count")
    op.drop_column("books", "publisher")
    op.drop_column("books", "isbn_13")
    op.drop_column("books", "isbn_10")
