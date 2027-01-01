from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import generate_token, hash_password, hash_token, verify_password
from app.models import User, UserSession
from app.schemas.auth import LoginRequest, RegisterRequest


@dataclass(frozen=True)
class AuthenticatedSession:
    user: User
    # The raw token. It can't be recovered later, because only its hash is stored.
    token: str


class AuthService:
    def __init__(self, session: Session, session_lifetime: timedelta) -> None:
        self.session = session
        self.session_lifetime = session_lifetime

    def register(self, data: RegisterRequest) -> AuthenticatedSession:
        user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
        self.session.add(user)
        try:
            self.session.flush()
        except IntegrityError as exc:
            self.session.rollback()
            if "uq_users_email" in str(exc.orig):
                raise ConflictError("An account with this email already exists") from exc
            raise
        return self._start_session(user)

    def login(self, data: LoginRequest) -> AuthenticatedSession:
        user = self.session.scalar(select(User).where(User.email == data.email))
        password_ok = verify_password(data.password, user.password_hash if user else None)
        if user is None or not password_ok:
            raise AuthenticationError("Incorrect email or password")

        self.session.execute(
            delete(UserSession).where(
                UserSession.user_id == user.id, UserSession.expires_at <= datetime.now(UTC)
            )
        )
        return self._start_session(user)

    def authenticate(self, token: str | None) -> User:
        """Return the user that a session token belongs to."""
        user_session = None
        if token:
            user_session = self.session.scalar(
                select(UserSession)
                .options(joinedload(UserSession.user))
                .where(
                    UserSession.token_hash == hash_token(token),
                    UserSession.expires_at > datetime.now(UTC),
                )
            )
        if user_session is None:
            raise AuthenticationError("Not signed in")
        return user_session.user

    def logout(self, token: str | None) -> None:
        """End the session immediately. Does nothing if it has already ended."""
        if token:
            self.session.execute(
                delete(UserSession).where(UserSession.token_hash == hash_token(token))
            )
            self.session.commit()

    def _start_session(self, user: User) -> AuthenticatedSession:
        token = generate_token()
        self.session.add(
            UserSession(
                user_id=user.id,
                token_hash=hash_token(token),
                expires_at=datetime.now(UTC) + self.session_lifetime,
            )
        )
        self.session.commit()
        return AuthenticatedSession(user=user, token=token)
