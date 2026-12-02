
"""add query performance indexes

Revision ID: 7864fb2eba34
Revises: fa3b31041477
"""

from typing import Sequence, Union

from alembic import op

# Revision identifiers.
revision: str = "7864fb2eba34"
down_revision: Union[str, Sequence[str], None] = "fa3b31041477"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add query performance indexes."""

    op.create_index(
        "ix_project_members_organization_user",
        "project_members",
        ["organization_id", "user_id"],
        unique=False,
    )

    op.create_index(
        "ix_projects_organization_status",
        "projects",
        ["organization_id", "status"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_organization_assignee_status",
        "tasks",
        ["organization_id", "assigned_to", "status"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_organization_due_date",
        "tasks",
        ["organization_id", "due_date"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_organization_project_status",
        "tasks",
        ["organization_id", "project_id", "status"],
        unique=False,
    )


def downgrade() -> None:
    """Remove query performance indexes."""

    op.drop_index(
        "ix_tasks_organization_project_status",
        table_name="tasks",
    )

    op.drop_index(
        "ix_tasks_organization_due_date",
        table_name="tasks",
    )

    op.drop_index(
        "ix_tasks_organization_assignee_status",
        table_name="tasks",
    )

    op.drop_index(
        "ix_projects_organization_status",
        table_name="projects",
    )

    op.drop_index(
        "ix_project_members_organization_user",
        table_name="project_members",
    )
