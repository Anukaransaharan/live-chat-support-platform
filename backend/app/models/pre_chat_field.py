import uuid
from enum import Enum
from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    ForeignKey,
    DateTime,
    Enum as SQLAlchemyEnum,
    CheckConstraint,
    Index,
    func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FieldType(str, Enum):
    TEXT = "text"
    EMAIL = "email"
    PHONE = "phone"
    DROPDOWN = "dropdown"
    TEXTAREA = "textarea"


class PreChatField(Base):
    __tablename__ = "pre_chat_fields"

    __table_args__ = (
        CheckConstraint(
            "position >= 0",
            name="ck_pre_chat_fields_position"
        ),
        Index(
            "ix_pre_chat_fields_inbox_position",
            "inbox_id",
            "position"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    inbox_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("inboxes.id", ondelete="CASCADE"),
        nullable=False
    )

    label: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    field_type: Mapped[FieldType] = mapped_column(
        SQLAlchemyEnum(
            FieldType,
            name="pre_chat_field_type",
            values_callable=lambda enum: [
                member.value for member in enum
            ]
        ),
        nullable=False
    )

    is_required: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    options: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        nullable=False
    )

    position: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )