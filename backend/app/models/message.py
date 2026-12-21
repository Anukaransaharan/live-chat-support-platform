from uuid import UUID, uuid4
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    ForeignKey,
    DateTime,
    Text,
    String,
    Enum as SQLAlchemyEnum,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SenderType(str, Enum):
    VISITOR = "visitor"
    STAFF = "staff"


class Message(Base):
    __tablename__ = "messages"

    __table_args__ = (
        UniqueConstraint(
            "conversation_id", "client_message_id", name="uq_client_message"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, index=True
    )

    sender_type: Mapped[SenderType] = mapped_column(
        SQLAlchemyEnum(
            SenderType,
            name="sender_type",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
    )

    sender_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    sender_visitor_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("visitors.id"), nullable=True
    )

    sender_name: Mapped[str] = mapped_column(String(150), nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)

    client_message_id: Mapped[UUID] = mapped_column(nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
