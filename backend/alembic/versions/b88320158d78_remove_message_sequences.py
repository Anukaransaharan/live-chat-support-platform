"""remove message sequences

Revision ID: b88320158d78
Revises: 710b99615740
Create Date: 2026-12-21 21:10:00.218656

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b88320158d78'
down_revision: Union[str, Sequence[str], None] = '710b99615740'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint("uq_message_sequence", "messages", type_="unique")
    op.drop_column("messages", "sequence_number")
    op.drop_column("conversations", "last_message_sequence")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column("messages", sa.Column("sequence_number", sa.Integer()))
    op.add_column("conversations", sa.Column("last_message_sequence", sa.Integer()))
    op.execute("""
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY conversation_id ORDER BY created_at, id
            ) AS position_number
            FROM messages
        )
        UPDATE messages SET sequence_number = ranked.position_number
        FROM ranked WHERE messages.id = ranked.id
    """)
    op.execute("""
        UPDATE conversations SET last_message_sequence = (
            SELECT COUNT(*) FROM messages WHERE conversation_id = conversations.id
        )
    """)
    op.alter_column("messages", "sequence_number", nullable=False)
    op.alter_column("conversations", "last_message_sequence", nullable=False)
    op.create_unique_constraint(
        "uq_message_sequence", "messages", ["conversation_id", "sequence_number"]
    )
