"""Persist revocable, rotating refresh tokens.

Revision ID: 0002_refresh_tokens
Revises: 0001_initial_schema
"""

from alembic import op

revision = "0002_refresh_tokens"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE TABLE refresh_tokens (id UUID PRIMARY KEY, user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, token_digest VARCHAR(64) NOT NULL UNIQUE, expires_at TIMESTAMPTZ NOT NULL, revoked_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute("CREATE INDEX ix_refresh_tokens_user_expires ON refresh_tokens(user_id, expires_at)")


def downgrade() -> None:
    op.execute("DROP TABLE refresh_tokens")
