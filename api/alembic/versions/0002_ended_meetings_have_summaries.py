"""Ended meetings always have a summary.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-23
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint(
        "meetings_summary_when_ended", "meetings", "(ended_at IS NULL) = (summary IS NULL)"
    )


def downgrade() -> None:
    op.drop_constraint("meetings_summary_when_ended", "meetings", type_="check")
