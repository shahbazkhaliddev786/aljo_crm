"""add users, sessions and contact owners

Revision ID: 9529b582e5fc
Revises: f00a3b26f9d3
Create Date: 2027-01-01 16:39:35.141180

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9529b582e5fc"
down_revision: str | Sequence[str] | None = "f00a3b26f9d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Existing contacts have no owner, and guessing one could show them to the wrong person.
    op.execute(
        """
        DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM contacts) THEN
                RAISE EXCEPTION 'The contacts table has rows without an owner. Delete them or '
                    'reset the database (docker compose down -v), then migrate again.';
            END IF;
        END $$
        """
    )
    op.create_table(
        "users",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_table(
        "user_sessions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_sessions")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_user_sessions_token_hash")),
    )
    op.create_index(op.f("ix_user_sessions_user_id"), "user_sessions", ["user_id"], unique=False)
    op.add_column("contacts", sa.Column("owner_id", sa.Uuid(), nullable=False))
    op.drop_constraint(op.f("uq_contacts_email"), "contacts", type_="unique")
    op.create_unique_constraint("uq_contacts_owner_id_email", "contacts", ["owner_id", "email"])
    op.create_foreign_key(
        op.f("fk_contacts_owner_id_users"),
        "contacts",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f("fk_contacts_owner_id_users"), "contacts", type_="foreignkey")
    op.drop_constraint("uq_contacts_owner_id_email", "contacts", type_="unique")
    op.create_unique_constraint(
        op.f("uq_contacts_email"), "contacts", ["email"], postgresql_nulls_not_distinct=False
    )
    op.drop_column("contacts", "owner_id")
    op.drop_index(op.f("ix_user_sessions_user_id"), table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_table("users")
