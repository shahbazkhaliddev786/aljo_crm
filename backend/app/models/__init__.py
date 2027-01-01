"""Import every model here so Alembic can detect it."""

from app.models.base import Base
from app.models.contact import Contact
from app.models.user import User, UserSession

__all__ = ["Base", "Contact", "User", "UserSession"]
