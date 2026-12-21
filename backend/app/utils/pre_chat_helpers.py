import re
from uuid import UUID

from fastapi import HTTPException
from pydantic import EmailStr, TypeAdapter, ValidationError

from app.models.pre_chat_field import PreChatField, FieldType


def validate_pre_chat_answers(
    fields: list[PreChatField], answers: dict[UUID, str]
) -> dict[UUID, str]:

    validated_answers = {}

    field_ids = {field.id for field in fields}

    if set(answers) - field_ids:
        raise HTTPException(status_code=422, detail="Unknown form field submitted")

    for field in fields:

        value = answers.get(field.id, "").strip()

        if field.is_required and not value:
            raise HTTPException(status_code=422, detail=f"{field.label} is required")

        if not value:
            continue

        if len(value) > 2000:
            raise HTTPException(status_code=422, detail=f"{field.label} is too long")

        if field.field_type == FieldType.EMAIL:
            try:
                value = TypeAdapter(EmailStr).validate_python(value)
            except ValidationError:
                raise HTTPException(
                    status_code=422, detail=f"Invalid email: {field.label}"
                )

        elif field.field_type == FieldType.PHONE:
            if not re.fullmatch(r"\+?[0-9]{7,15}", value):
                raise HTTPException(
                    status_code=422, detail=f"Invalid phone number: {field.label}"
                )

        elif field.field_type == FieldType.DROPDOWN:
            if value not in field.options:
                raise HTTPException(
                    status_code=422, detail=f"Invalid option: {field.label}"
                )

        validated_answers[field.id] = value

    return validated_answers
