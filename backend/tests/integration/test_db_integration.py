"""Constraints and services against a real PostgreSQL database."""

from datetime import UTC, datetime, timedelta

import pytest
from redis import Redis
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Contact, User, UserSession
from app.schemas.contact import ContactCreate, ContactUpdate
from app.services.contact import ContactService
from app.services.health import HealthService

pytestmark = pytest.mark.integration

ADA = ContactCreate(first_name="Ada", last_name="Lovelace", email="ada@example.com")


def add_user(session: Session, email: str) -> User:
    user = User(name="Test User", email=email, password_hash="unused")  # noqa: S106
    session.add(user)
    session.commit()
    return user


def test_contact_lifecycle(session: Session) -> None:
    service = ContactService(session, add_user(session, "a@example.com").id)

    contact = service.create(ADA)
    assert service.get(contact.id) is contact
    service.update(contact.id, ContactUpdate(company="Analytical"))
    session.expire_all()
    assert service.get(contact.id).company == "Analytical"
    service.delete(contact.id)

    with pytest.raises(NotFoundError):
        service.get(contact.id)


def test_contact_email_is_unique_for_each_owner(session: Session) -> None:
    first = ContactService(session, add_user(session, "a@example.com").id)
    second = ContactService(session, add_user(session, "b@example.com").id)
    first.create(ADA)
    second.create(ADA)

    with pytest.raises(ConflictError):
        first.create(ADA)

    # The failed insert must leave the session usable.
    assert first.list(limit=10, offset=0).total == 1


def test_user_email_is_unique(session: Session) -> None:
    add_user(session, "a@example.com")
    with pytest.raises(IntegrityError, match="uq_users_email"):
        add_user(session, "a@example.com")


def test_deleting_a_user_deletes_their_data(session: Session) -> None:
    user = add_user(session, "a@example.com")
    ContactService(session, user.id).create(ADA)
    expires_at = datetime.now(UTC) + timedelta(days=1)
    session.add(UserSession(user_id=user.id, token_hash="a" * 64, expires_at=expires_at))
    session.commit()

    session.delete(user)
    session.commit()

    assert session.scalar(select(func.count(Contact.id))) == 0
    assert session.scalar(select(func.count(UserSession.id))) == 0


def test_readiness_with_everything_up(session: Session) -> None:
    assert HealthService(session).readiness().status == "ok"


def test_readiness_reports_a_redis_outage(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    unreachable = Redis.from_url("redis://localhost:1")
    monkeypatch.setattr("app.services.health.Redis.from_url", lambda *_, **__: unreachable)

    readiness = HealthService(session).readiness()

    assert (readiness.status, readiness.database, readiness.redis) == ("unavailable", True, False)
