"""KH: when a draft that waits for AI quota goes on (D98).

Revision ID: kh0020
Revises: kh0019
Create Date: 2026-11-29 17:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

import mealie.db.migration_types

# revision identifiers, used by Alembic.
revision = "kh0020"
down_revision: str | None = "kh0019"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None

NaiveDateTime = mealie.db.migration_types.NaiveDateTime


def upgrade():
    """Adds the column empty: no draft waits yet."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.add_column(sa.Column("retry_at", NaiveDateTime(), nullable=True))
        batch_op.create_index(batch_op.f("ix_kh_drafts_retry_at"), ["retry_at"], unique=False)


def downgrade():
    """Drops the column again."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.drop_index(batch_op.f("ix_kh_drafts_retry_at"))
        batch_op.drop_column("retry_at")
