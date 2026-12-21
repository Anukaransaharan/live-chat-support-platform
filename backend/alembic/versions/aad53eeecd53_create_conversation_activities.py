"""create conversation activities

Revision ID: aad53eeecd53
Revises: b88320158d78
Create Date: 2026-12-22 00:01:29.565683

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aad53eeecd53'
down_revision: Union[str, Sequence[str], None] = 'b88320158d78'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "conversation_activities",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("conversation_id", sa.UUID(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("previous_agent_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("target_agent_id", sa.UUID(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("event_type", sa.Enum(
            "assigned", "transferred", "resolved", "reopened", "responder_changed",
            name="activity_event_type",
        ), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.clock_timestamp(), nullable=False),
    )
    op.create_index("ix_conversation_activities_conversation_id", "conversation_activities", ["conversation_id"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("conversation_activities")
    sa.Enum(name="activity_event_type").drop(op.get_bind())
