"""M5.1 home location: optional room / shelf / box on each book.

Revision ID: 0006_home_location
Revises: 0005_reading_statuses
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_home_location"
down_revision: str | None = "0005_reading_statuses"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("books", sa.Column("home_room", sa.String(length=80), nullable=True))
    op.add_column("books", sa.Column("home_shelf", sa.String(length=80), nullable=True))
    op.add_column("books", sa.Column("home_box", sa.String(length=80), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("books") as batch_op:
        batch_op.drop_column("home_box")
        batch_op.drop_column("home_shelf")
        batch_op.drop_column("home_room")
