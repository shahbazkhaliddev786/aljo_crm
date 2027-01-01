"""Import every model here so Alembic can detect it."""

from app.models.base import Base
from app.models.contact import Contact

__all__ = ["Base", "Contact"]
