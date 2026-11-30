"""Add expenses table."""

from alembic import op
import sqlalchemy as sa


revision = "4d82a1c7e950"
down_revision = "8c71d4a2f650"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "expenses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(length=40), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("reference_number", sa.String(length=100)),
        sa.Column("vendor", sa.String(length=120)),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true()
        )
    )

    op.create_index(
        "ix_expenses_expense_date",
        "expenses",
        ["expense_date"]
    )


def downgrade():
    op.drop_index(
        "ix_expenses_expense_date",
        table_name="expenses"
    )
    op.drop_table("expenses")