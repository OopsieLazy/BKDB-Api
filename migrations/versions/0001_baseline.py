"""M1 baseline schema: Dewey tables, authors, books, book_images.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ddc_classes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("label", sa.String(length=120), nullable=False),
    )
    op.create_table(
        "ddc_divisions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("class_id", sa.Integer(), sa.ForeignKey("ddc_classes.id"), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
    )
    op.create_index("ix_ddc_divisions_class_id", "ddc_divisions", ["class_id"])
    op.create_table(
        "ddc_sections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("division_id", sa.Integer(), sa.ForeignKey("ddc_divisions.id"), nullable=False),
        sa.Column("label", sa.String(length=160), nullable=False),
    )
    op.create_index("ix_ddc_sections_division_id", "ddc_sections", ["division_id"])
    op.create_table(
        "authors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
    )
    op.create_index("ix_authors_name", "authors", ["name"], unique=True)
    op.create_table(
        "books",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("synopsis", sa.Text(), nullable=True),
        sa.Column("date_published", sa.Date(), nullable=True),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("authors.id"), nullable=False),
        sa.Column("division_id", sa.Integer(), sa.ForeignKey("ddc_divisions.id"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_books_title", "books", ["title"])
    op.create_index("ix_books_author_id", "books", ["author_id"])
    op.create_index("ix_books_division_id", "books", ["division_id"])
    op.create_table(
        "book_images",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("image_path", sa.String(length=500), nullable=False),
    )
    op.create_index("ix_book_images_book_id", "book_images", ["book_id"])


def downgrade() -> None:
    op.drop_table("book_images")
    op.drop_table("books")
    op.drop_table("authors")
    op.drop_table("ddc_sections")
    op.drop_table("ddc_divisions")
    op.drop_table("ddc_classes")
