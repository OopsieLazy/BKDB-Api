"""M2.7 shelving: strict Dewey number, local collection, and shelf call number.

Revision ID: 0003_shelving
Revises: 0002_isbn_covers
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_shelving"
down_revision: str | None = "0002_isbn_covers"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("books", sa.Column("dewey_number", sa.String(length=32), nullable=True))
    op.add_column("books", sa.Column("collection", sa.String(length=80), nullable=True))
    op.add_column("books", sa.Column("call_number", sa.String(length=40), nullable=True))
    op.create_index("ix_books_collection", "books", ["collection"])


def downgrade() -> None:
    op.drop_index("ix_books_collection", table_name="books")
    op.drop_column("books", "call_number")
    op.drop_column("books", "collection")
    op.drop_column("books", "dewey_number")
