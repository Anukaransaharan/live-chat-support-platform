from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pre_chat_field import PreChatField, FieldType
from app.schemas.pre_chat_field import PreChatFieldCreate
from app.services.inbox_service import get_inbox_details
from app.repositories.pre_chat_field_repository import create_field
from app.repositories.pre_chat_field_repository import get_inbox_fields
from app.schemas.pre_chat_field import PreChatFieldUpdate
from app.repositories.pre_chat_field_repository import (
    get_field_by_id,
    update_field,
    delete_field,
)


def validate_field_options(field_type: FieldType, options: list[str]):

    if field_type == FieldType.DROPDOWN:
        if not options or any(not option.strip() for option in options):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Dropdown requires non-empty options",
            )

        if len(set(options)) != len(options):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Dropdown options must be unique",
            )

    elif options:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only dropdown fields can have options",
        )


async def add_field(
    inbox_id: UUID, data: PreChatFieldCreate, db: AsyncSession
) -> PreChatField:

    await get_inbox_details(inbox_id, db)

    validate_field_options(data.field_type, data.options)

    field = PreChatField(inbox_id=inbox_id, **data.model_dump())

    try:
        field = await create_field(field, db)
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return field


async def list_fields(inbox_id: UUID, db: AsyncSession) -> list[PreChatField]:

    await get_inbox_details(inbox_id, db)

    return await get_inbox_fields(inbox_id, db)


async def get_field_details(
    inbox_id: UUID, field_id: UUID, db: AsyncSession
) -> PreChatField:

    field = await get_field_by_id(inbox_id, field_id, db)

    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Form field not found"
        )

    return field


async def edit_field(
    inbox_id: UUID, field_id: UUID, data: PreChatFieldUpdate, db: AsyncSession
) -> PreChatField:

    field = await get_field_details(inbox_id, field_id, db)

    update_data = data.model_dump(exclude_none=True)

    field_type = update_data.get("field_type", field.field_type)
    options = update_data.get("options", field.options)

    validate_field_options(field_type, options)

    for key, value in update_data.items():
        setattr(field, key, value)

    try:
        field = await update_field(field, db)
        await db.commit()

    except Exception:
        await db.rollback()
        raise

    return field


async def remove_field(inbox_id: UUID, field_id: UUID, db: AsyncSession) -> None:

    field = await get_field_details(inbox_id, field_id, db)

    try:
        await delete_field(field, db)
        await db.commit()

    except Exception:
        await db.rollback()
        raise
