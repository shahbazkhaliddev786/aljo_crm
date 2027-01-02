import uuid
from datetime import datetime
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.common import Email, Name, NoNul

Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50), NoNul]
Company = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), NoNul
]


class ContactCreate(BaseModel):
    first_name: Name
    last_name: Name
    email: Email
    phone: Phone | None = None
    company: Company | None = None


def _hide_null(schema: dict[str, Any]) -> None:
    """Describe an optional field by its type alone, without null."""
    schema.update(schema.pop("anyOf")[0])


class ContactUpdate(BaseModel):
    """A partial update. Fields left out of the request stay unchanged."""

    # None means "left out" here. Sending null is rejected, so the API schema doesn't offer it.
    first_name: Name | None = Field(default=None, json_schema_extra=_hide_null)
    last_name: Name | None = Field(default=None, json_schema_extra=_hide_null)
    email: Email | None = Field(default=None, json_schema_extra=_hide_null)
    phone: Phone | None = None
    company: Company | None = None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self) -> Self:
        for field in ("first_name", "last_name", "email"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None
    company: str | None
    created_at: datetime
    updated_at: datetime
