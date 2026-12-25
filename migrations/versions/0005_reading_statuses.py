"""MAL-like reading statuses: allow on_hold and dropped alongside existing ones.

Revision ID: 0005_reading_statuses
Revises: 0004_reading_tracker
Create Date: 2026-12-24
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_reading_statuses"
down_revision: str | None = "0004_reading_tracker"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

OLD_STATUSES = "status IN ('want_to_read', 'reading', 'read')"
NEW_STATUSES = "status IN ('want_to_read', 'reading', 'read', 'on_hold', 'dropped')"


def upgrade() -> None:
    # SQLite cannot edit a CHECK constraint in place; batch mode recreates the
    # table, copying existing rows/indexes while applying the new constraint.
    with op.batch_alter_table("reading_entries", recreate="always") as batch_op:
        batch_op.drop_constraint("ck_reading_entries_status", type_="check")
        batch_op.create_check_constraint("ck_reading_entries_status", NEW_STATUSES)


def downgrade() -> None:
    # Fold new-only statuses back into the old set so the old constraint holds.
    op.execute(
        "UPDATE reading_entries SET status = 'want_to_read' WHERE status IN ('on_hold', 'dropped')"
    )
    with op.batch_alter_table("reading_entries", recreate="always") as batch_op:
        batch_op.drop_constraint("ck_reading_entries_status", type_="check")
        batch_op.create_check_constraint("ck_reading_entries_status", OLD_STATUSES)
