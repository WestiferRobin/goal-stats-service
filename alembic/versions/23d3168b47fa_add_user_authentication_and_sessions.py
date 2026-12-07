"""Add user authentication and sessions.

Revision ID: 23d3168b47fa
Revises: f31a6e208b47
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "23d3168b47fa"
down_revision: str | Sequence[str] | None = "f31a6e208b47"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Protect existing user records during migration.
    # Extend the existing users table.
    op.add_column(
        "users",
        sa.Column("email", sa.String(254), nullable=True),
    )

    op.add_column(
        "users",
        sa.Column("password_hash", sa.Text(), nullable=True),
    )

    op.create_unique_constraint(
        op.f("uq_users_email"),
        "users",
        ["email"],
    )

    op.create_check_constraint(
        op.f("ck_users_email_normalized"),
        "users",
        "email = lower(btrim(email)) AND email <> ''",
    )

    op.create_check_constraint(
        op.f("ck_users_credentials_complete"),
        "users",
        "(email IS NULL AND password_hash IS NULL) OR "
        "(email IS NOT NULL AND password_hash IS NOT NULL)",
    )

    # Create the server-side sessions table.
    op.create_table(
        "user_sessions",
        sa.Column(
            "session_id",
            sa.Integer(),
            sa.Identity(),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "token_hash",
            sa.String(64),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint(
            "session_id",
            name=op.f("pk_user_sessions"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name=op.f("fk_user_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "token_hash",
            name=op.f("uq_user_sessions_token_hash"),
        ),
    )

    op.create_index(
        op.f("ix_user_sessions_user_id"),
        "user_sessions",
        ["user_id"],
    )

    op.create_index(
        op.f("ix_user_sessions_expires_at"),
        "user_sessions",
        ["expires_at"],
    )


def downgrade() -> None:
    # Prevent accidental loss of registered accounts.
    connection = op.get_bind()

    connection.execute(sa.text("LOCK TABLE users, user_sessions IN ACCESS EXCLUSIVE MODE"))

    user_count = connection.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE email IS NOT NULL OR password_hash IS NOT NULL")
    ).scalar_one()

    session_count = connection.execute(sa.text("SELECT COUNT(*) FROM user_sessions")).scalar_one()

    if user_count > 0 or session_count > 0:
        raise RuntimeError("Cannot downgrade while registered users or sessions exist.")

    op.drop_index(
        op.f("ix_user_sessions_expires_at"),
        table_name="user_sessions",
    )

    op.drop_index(
        op.f("ix_user_sessions_user_id"),
        table_name="user_sessions",
    )

    op.drop_table("user_sessions")

    op.drop_constraint(
        op.f("ck_users_credentials_complete"),
        "users",
        type_="check",
    )

    op.drop_constraint(
        op.f("ck_users_email_normalized"),
        "users",
        type_="check",
    )

    op.drop_constraint(
        op.f("uq_users_email"),
        "users",
        type_="unique",
    )

    op.drop_column("users", "password_hash")
    op.drop_column("users", "email")
