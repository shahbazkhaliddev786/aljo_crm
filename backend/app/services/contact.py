import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Contact
from app.schemas.common import Page
from app.schemas.contact import ContactCreate, ContactRead, ContactUpdate


class ContactService:
    """Manages one user's contacts. Other users' contacts are treated as missing."""

    def __init__(self, session: Session, owner_id: uuid.UUID) -> None:
        self.session = session
        self.owner_id = owner_id

    def create(self, data: ContactCreate) -> Contact:
        contact = Contact(owner_id=self.owner_id, **data.model_dump())
        self.session.add(contact)
        self._commit(data.email)
        return contact

    def list(self, *, limit: int, offset: int) -> Page[ContactRead]:
        owned = Contact.owner_id == self.owner_id
        total = self.session.scalar(select(func.count(Contact.id)).where(owned)) or 0
        contacts = self.session.scalars(
            select(Contact)
            .where(owned)
            .order_by(Contact.created_at.desc(), Contact.id)
            .limit(limit)
            .offset(offset)
        )
        return Page(
            items=[ContactRead.model_validate(contact) for contact in contacts],
            total=total,
            limit=limit,
            offset=offset,
        )

    def get(self, contact_id: uuid.UUID) -> Contact:
        contact = self.session.scalar(
            select(Contact).where(Contact.id == contact_id, Contact.owner_id == self.owner_id)
        )
        if contact is None:
            raise NotFoundError("Contact not found")
        return contact

    def update(self, contact_id: uuid.UUID, data: ContactUpdate) -> Contact:
        contact = self.get(contact_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(contact, field, value)
        self._commit(data.email)
        return contact

    def delete(self, contact_id: uuid.UUID) -> None:
        self.session.delete(self.get(contact_id))
        self.session.commit()

    def _commit(self, email: str | None) -> None:
        """Commit, relying on the unique constraint so that concurrent requests can't race."""
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            if "uq_contacts_owner_id_email" in str(exc.orig):
                raise ConflictError(f"A contact with the email {email} already exists") from exc
            raise
