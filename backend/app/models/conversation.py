from uuid import UUID, uuid4
from datetime import datetime
from enum import Enum

from sqlalchemy import ForeignKey, DateTime, Enum as SQLAlchemyEnum, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ConversationStatus(str, Enum):
    OPEN = "open"
    PENDING = "pending"
    RESOLVED = "resolved"


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    inbox_id: Mapped[UUID] = mapped_column(
        ForeignKey("inboxes.id"), nullable=False, index=True
    )

    visitor_id: Mapped[UUID] = mapped_column(
        ForeignKey("visitors.id"), nullable=False, index=True
    )

    assigned_to: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    status: Mapped[ConversationStatus] = mapped_column(
        SQLAlchemyEnum(
            ConversationStatus,
            name="conversation_status",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=ConversationStatus.OPEN,
        nullable=False,
        index=True,
    )

    last_message_sequence: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
