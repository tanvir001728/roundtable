"""Initial schema.

Revision ID: 0001
Revises:
Create Date: 2026-11-22
"""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)
SEQUENCES = ("issue_ids", "todo_ids", "meeting_ids")
TABLES_IN_DROP_ORDER = (
    "meeting_ratings",
    "meeting_attendees",
    "meetings",
    "todos",
    "issues",
    "milestones",
    "rocks",
    "scores",
    "measurables",
    "memberships",
    "users",
    "teams",
    "companies",
)


def upgrade() -> None:
    for seq in SEQUENCES:
        op.execute(f"CREATE SEQUENCE {seq} START 100")

    op.create_table(
        "companies",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("timezone", sa.Text, nullable=False),
    )
    op.create_table(
        "teams",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("company_id", sa.Text, sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("name", sa.Text, nullable=False),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("company_id", sa.Text, sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("email", sa.Text, nullable=False, unique=True),
        sa.Column("role", sa.Text, nullable=False),
        sa.CheckConstraint("role IN ('admin', 'team_member', 'observer')", name="users_role_valid"),
    )
    op.create_table(
        "memberships",
        sa.Column("user_id", sa.Text, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), primary_key=True),
    )

    op.create_table(
        "measurables",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("owner_id", sa.Text, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("unit", sa.Text, nullable=False),
        sa.Column("goal_type", sa.Text, nullable=False),
        sa.Column("goal_value", sa.Numeric),
        sa.Column("goal_min", sa.Numeric),
        sa.Column("goal_max", sa.Numeric),
        sa.UniqueConstraint("id", "team_id", name="measurables_id_team_key"),
        sa.CheckConstraint(
            "goal_type IN ('at_least', 'at_most', 'between', 'exactly')", name="measurables_goal_type_valid"
        ),
        sa.CheckConstraint(
            "(goal_type = 'between' AND goal_min IS NOT NULL AND goal_max IS NOT NULL"
            " AND goal_min <= goal_max AND goal_value IS NULL)"
            " OR (goal_type <> 'between' AND goal_value IS NOT NULL"
            " AND goal_min IS NULL AND goal_max IS NULL)",
            name="measurables_goal_shape",
        ),
    )
    op.create_table(
        "scores",
        sa.Column("measurable_id", sa.Text, sa.ForeignKey("measurables.id"), primary_key=True),
        sa.Column("week_start", sa.Date, primary_key=True),
        sa.Column("value", sa.Numeric, nullable=False),
        sa.Column("updated_at", TZ),
        sa.Column("updated_by", sa.Text, sa.ForeignKey("users.id")),
        sa.CheckConstraint("EXTRACT(ISODOW FROM week_start) = 1", name="scores_week_is_monday"),
        sa.CheckConstraint("(updated_at IS NULL) = (updated_by IS NULL)", name="scores_updated_together"),
    )

    op.create_table(
        "rocks",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("owner_id", sa.Text, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("quarter", sa.Text, nullable=False),
        sa.Column("seeded_status", sa.Text, nullable=False),
        sa.CheckConstraint("quarter ~ '^[0-9]{4}-Q[1-4]$'", name="rocks_quarter_format"),
        sa.CheckConstraint(
            "seeded_status IN ('on_track', 'off_track', 'complete')", name="rocks_seeded_status_valid"
        ),
    )
    op.create_table(
        "milestones",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("rock_id", sa.Text, sa.ForeignKey("rocks.id"), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("due_date", sa.Date, nullable=False),
        sa.Column("done", sa.Boolean, nullable=False, server_default=sa.text("false")),
    )

    op.create_table(
        "issues",
        sa.Column("id", sa.Text, primary_key=True, server_default=sa.text("'i' || nextval('issue_ids')")),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("owner_id", sa.Text, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("priority", sa.SmallInteger),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("solved_at", TZ),
        sa.Column("resolution_note", sa.Text),
        sa.Column("source_measurable_id", sa.Text),
        sa.Column("source_week_start", sa.Date),
        sa.UniqueConstraint("id", "team_id", name="issues_id_team_key"),
        sa.ForeignKeyConstraint(
            ["source_measurable_id", "team_id"],
            ["measurables.id", "measurables.team_id"],
            name="issues_source_measurable_fkey",
        ),
        sa.CheckConstraint("length(btrim(title)) BETWEEN 1 AND 200", name="issues_title_length"),
        sa.CheckConstraint("priority IS NULL OR priority BETWEEN 1 AND 5", name="issues_priority_range"),
        sa.CheckConstraint(
            "(source_measurable_id IS NULL) = (source_week_start IS NULL)", name="issues_source_complete"
        ),
        sa.CheckConstraint(
            "source_week_start IS NULL OR EXTRACT(ISODOW FROM source_week_start) = 1",
            name="issues_source_week_is_monday",
        ),
        sa.CheckConstraint(
            "(solved_at IS NULL AND resolution_note IS NULL)"
            " OR (solved_at IS NOT NULL AND resolution_note IS NOT NULL"
            " AND length(btrim(resolution_note)) > 0)",
            name="issues_solved_has_note",
        ),
        sa.CheckConstraint(
            "solved_at IS NULL OR solved_at >= created_at", name="issues_solved_after_created"
        ),
    )
    op.create_index(
        "one_open_issue_per_cell",
        "issues",
        ["source_measurable_id", "source_week_start"],
        unique=True,
        postgresql_where=sa.text("solved_at IS NULL"),
    )
    op.execute(
        "CREATE INDEX issues_open_order ON issues (team_id, priority DESC NULLS LAST, created_at)"
        " WHERE solved_at IS NULL"
    )

    op.create_table(
        "todos",
        sa.Column("id", sa.Text, primary_key=True, server_default=sa.text("'t' || nextval('todo_ids')")),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("owner_id", sa.Text, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("due_date", sa.Date, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("done_at", TZ),
        sa.Column("source_issue_id", sa.Text),
        sa.ForeignKeyConstraint(
            ["source_issue_id", "team_id"], ["issues.id", "issues.team_id"], name="todos_source_issue_fkey"
        ),
        sa.CheckConstraint("length(btrim(title)) BETWEEN 1 AND 200", name="todos_title_length"),
        sa.CheckConstraint("done_at IS NULL OR done_at >= created_at", name="todos_done_after_created"),
    )
    op.create_index("todos_by_due", "todos", ["team_id", "due_date"])

    op.create_table(
        "meetings",
        sa.Column("id", sa.Text, primary_key=True, server_default=sa.text("'mt' || nextval('meeting_ids')")),
        sa.Column("team_id", sa.Text, sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("facilitator_id", sa.Text, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("started_at", TZ, nullable=False),
        sa.Column("ended_at", TZ),
        sa.Column("current_section", sa.Text),
        sa.Column("section_started_at", TZ),
        sa.Column("summary", sa.dialects.postgresql.JSONB),
        sa.CheckConstraint(
            "current_section IS NULL OR current_section IN ('scorecard', 'ids', 'conclude')",
            name="meetings_section_valid",
        ),
        sa.CheckConstraint("ended_at IS NULL OR ended_at >= started_at", name="meetings_end_after_start"),
        sa.CheckConstraint(
            "ended_at IS NOT NULL OR (current_section IS NOT NULL AND section_started_at IS NOT NULL)",
            name="meetings_active_has_section",
        ),
    )
    op.create_index(
        "one_active_meeting_per_team",
        "meetings",
        ["team_id"],
        unique=True,
        postgresql_where=sa.text("ended_at IS NULL"),
    )
    op.create_table(
        "meeting_attendees",
        sa.Column("meeting_id", sa.Text, sa.ForeignKey("meetings.id"), primary_key=True),
        sa.Column("user_id", sa.Text, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("joined_at", TZ, nullable=False),
    )
    op.create_table(
        "meeting_ratings",
        sa.Column("meeting_id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, primary_key=True),
        sa.Column("rating", sa.SmallInteger, nullable=False),
        sa.Column("updated_at", TZ),
        sa.ForeignKeyConstraint(
            ["meeting_id", "user_id"],
            ["meeting_attendees.meeting_id", "meeting_attendees.user_id"],
            name="meeting_ratings_attendee_fkey",
        ),
        sa.CheckConstraint("rating BETWEEN 1 AND 10", name="meeting_ratings_range"),
    )


def downgrade() -> None:
    for table in TABLES_IN_DROP_ORDER:
        op.drop_table(table)
    for seq in SEQUENCES:
        op.execute(f"DROP SEQUENCE {seq}")
