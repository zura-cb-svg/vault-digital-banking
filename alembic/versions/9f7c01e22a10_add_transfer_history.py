"""Add transfer history and demo funding records."""
from alembic import op
import sqlalchemy as sa

revision = "9f7c01e22a10"
down_revision = "02e0a15dda0c"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "transfers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("from_account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=True),
        sa.Column("to_account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_transfers_amount_positive"),
        sa.CheckConstraint("(kind = 'transfer' AND from_account_id IS NOT NULL AND from_account_id <> to_account_id) OR (kind = 'demo_topup' AND from_account_id IS NULL)", name="ck_transfers_kind_accounts"),
    )
    op.create_index("ix_transfers_owner_id_id", "transfers", ["owner_id", "id"])

def downgrade():
    op.drop_index("ix_transfers_owner_id_id", table_name="transfers")
    op.drop_table("transfers")
