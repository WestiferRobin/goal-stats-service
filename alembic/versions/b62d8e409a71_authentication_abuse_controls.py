"""Add shared credential abuse counters without changing existing records.

Revision ID: b62d8e409a71
Revises: 23d3168b47fa
"""

import sqlalchemy as sa
from alembic import op

revision = "b62d8e409a71"
down_revision = "23d3168b47fa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_attempts",
        sa.Column("bucket", sa.String(64), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("bucket", "window_start", name=op.f("pk_auth_attempts")),
        sa.CheckConstraint("attempts > 0", name=op.f("ck_auth_attempts_attempts_positive")),
    )
    op.create_index(op.f("ix_auth_attempts_window_start"), "auth_attempts", ["window_start"])


def downgrade() -> None:
    # Fail closed: removing active protection state would reset abuse limits.
    op.execute("LOCK TABLE auth_attempts IN ACCESS EXCLUSIVE MODE")
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM auth_attempts) THEN
            RAISE EXCEPTION 'Auth counter downgrade refused: records exist' USING ERRCODE = '23514';
        END IF;
    END $$""")
    op.drop_index(op.f("ix_auth_attempts_window_start"), table_name="auth_attempts")
    op.drop_table("auth_attempts")
