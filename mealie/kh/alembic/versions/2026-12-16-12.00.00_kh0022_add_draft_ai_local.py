"""KH: whether the AI that read a draft is in the home network, for the review page (D107).

Revision ID: kh0022
Revises: kh0021
Create Date: 2026-12-16 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "kh0022"
down_revision: str | None = "kh0021"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade():
    """Adds the column empty: older drafts do not know where their AI was."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.add_column(sa.Column("ai_local", sa.Boolean(), nullable=True))


def downgrade():
    """Drops the column again."""
    with op.batch_alter_table("kh_drafts") as batch_op:
        batch_op.drop_column("ai_local")
