"""add assigned officer index"""

from alembic import op

revision = "2e1d5e5b3da7"
down_revision = "e90bb99c93ca"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_loan_applications_assigned_officer_id",
        "loan_applications",
        ["assigned_officer_id"],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(
        "ix_loan_applications_assigned_officer_id",
        table_name="loan_applications"
    )