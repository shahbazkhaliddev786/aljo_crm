import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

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


class ContactUpdate(BaseModel):
    """A partial update. Fields left out of the request stay unchanged."""

    first_name: Name | None = None
    last_name: Name | None = None
    email: Email | None = None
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
