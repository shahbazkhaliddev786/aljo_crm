from pydantic import BaseModel


class Page[T](BaseModel):
    """One page of results, with the total number of matches."""

    items: list[T]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    detail: str
