from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, StringConstraints


def _reject_nul(value: str) -> str:
    if "\0" in value:
        raise ValueError("must not contain NUL characters")
    return value


# PostgreSQL can't store NUL characters, so add this to every free text field.
NoNul = AfterValidator(_reject_nul)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100), NoNul]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Page[T](BaseModel):
    """One page of results, with the total number of matches."""

    items: list[T]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    detail: str
