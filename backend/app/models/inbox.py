import uuid 
from datetime import datetime

from sqlalchemy import String, Boolean, Text, DateTime, func
from sqlalchemy.dialects.postgresql import UUID , ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Inbox(Base):
    __tablename__ = "inboxes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    website_url: Mapped[str] = mapped_column(
        String(2048),
        nullable=False
    )
    
    allowed_origins: Mapped[list[str]] = mapped_column(
    ARRAY(String(2048)),
    default=list,
    nullable=False
    )

    widget_key: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        default=uuid.uuid4,
        unique=True,
        nullable=False
    )

    greeting_message: Mapped[str] = mapped_column(
        Text,
        default="Hello! How can we help you?",
        nullable=False
    )

    theme_color: Mapped[str] = mapped_column(
        String(7),
        default="#2563EB",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    auto_assignment: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    pre_chat_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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