"""M3 reading tracker: profiles, shelves, reading entries, Goodreads id.

Revision ID: 0004_reading_tracker
Revises: 0003_shelving
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_reading_tracker"
down_revision: str | None = "0003_shelving"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("books", sa.Column("goodreads_book_id", sa.Integer(), nullable=True))
    op.create_index("ix_books_goodreads_book_id", "books", ["goodreads_book_id"])

    op.create_table(
        "profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )

    op.create_table(
        "shelves",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("profiles.id"), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint("profile_id", "name", name="uq_shelves_profile_name"),
    )
    op.create_index("ix_shelves_profile_id", "shelves", ["profile_id"])

    op.create_table(
        "reading_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("profiles.id"), nullable=False),
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'want_to_read'"),
        ),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("review", sa.Text(), nullable=True),
        sa.Column("private_notes", sa.Text(), nullable=True),
        sa.Column("date_added", sa.Date(), nullable=True),
        sa.Column("date_started", sa.Date(), nullable=True),
        sa.Column("date_read", sa.Date(), nullable=True),
        sa.Column("current_page", sa.Integer(), nullable=True),
        sa.Column(
            "owned_copies",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "read_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('want_to_read', 'reading', 'read')",
            name="ck_reading_entries_status",
        ),
        sa.CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)",
            name="ck_reading_entries_rating",
        ),
        sa.CheckConstraint(
            "current_page IS NULL OR current_page >= 0",
            name="ck_reading_entries_current_page",
        ),
        sa.CheckConstraint("owned_copies >= 0", name="ck_reading_entries_owned_copies"),
        sa.CheckConstraint("read_count >= 0", name="ck_reading_entries_read_count"),
        sa.UniqueConstraint("profile_id", "book_id", name="uq_reading_entries_profile_book"),
    )
    op.create_index("ix_reading_entries_profile_id", "reading_entries", ["profile_id"])
    op.create_index("ix_reading_entries_book_id", "reading_entries", ["book_id"])
    op.create_index("ix_reading_entries_status", "reading_entries", ["status"])

    op.create_table(
        "reading_entry_shelves",
        sa.Column(
            "reading_entry_id",
            sa.Integer(),
            sa.ForeignKey("reading_entries.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "shelf_id",
            sa.Integer(),
            sa.ForeignKey("shelves.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    # Default single local profile and a reading entry for every existing book.
    op.execute("INSERT INTO profiles (id, name) VALUES (1, 'Owner')")
    op.execute(
        "INSERT INTO reading_entries (profile_id, book_id, status, owned_copies, read_count) "
        "SELECT 1, id, 'want_to_read', 1, 0 FROM books"
    )


def downgrade() -> None:
    op.drop_table("reading_entry_shelves")
    op.drop_index("ix_reading_entries_status", table_name="reading_entries")
    op.drop_index("ix_reading_entries_book_id", table_name="reading_entries")
    op.drop_index("ix_reading_entries_profile_id", table_name="reading_entries")
    op.drop_table("reading_entries")
    op.drop_index("ix_shelves_profile_id", table_name="shelves")
    op.drop_table("shelves")
    op.drop_table("profiles")
    op.drop_index("ix_books_goodreads_book_id", table_name="books")
    op.drop_column("books", "goodreads_book_id")
