"""Scores and Issues carry an edit version, for lost-update protection.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-25
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SEQUENCE edit_versions")
    op.execute("ALTER TABLE scores ADD COLUMN version bigint NOT NULL DEFAULT nextval('edit_versions')")
    op.execute("ALTER TABLE issues ADD COLUMN version bigint NOT NULL DEFAULT nextval('edit_versions')")


def downgrade() -> None:
    op.execute("ALTER TABLE issues DROP COLUMN version")
    op.execute("ALTER TABLE scores DROP COLUMN version")
    op.execute("DROP SEQUENCE edit_versions")
