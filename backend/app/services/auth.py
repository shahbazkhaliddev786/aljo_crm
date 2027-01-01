from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.rate_limit import RateLimiter
from app.core.security import generate_token, hash_password, hash_token, verify_password
from app.models import User, UserSession
from app.schemas.auth import LoginRequest, RegisterRequest

# Every login attempt counts towards the IP limit, including successful ones, so it leaves
# room for an office that shares one address.
LOGIN_WINDOW = timedelta(minutes=15)
LOGINS_PER_ACCOUNT = 10
LOGINS_PER_IP = 100
REGISTRATION_WINDOW = timedelta(hours=1)
REGISTRATIONS_PER_IP = 20


@dataclass(frozen=True)
class AuthenticatedSession:
    user: User
    # The raw token. It can't be recovered later, because only its hash is stored.
    token: str


class AuthService:
    def __init__(
        self, session: Session, rate_limiter: RateLimiter, session_lifetime: timedelta
    ) -> None:
        self.session = session
        self.rate_limiter = rate_limiter
        self.session_lifetime = session_lifetime

    def register(
        self, data: RegisterRequest, *, client_ip: str, replaced_token: str | None
    ) -> AuthenticatedSession:
        """Create an account and sign in. This ends the session that the browser had before."""
        self.rate_limiter.hit(
            f"register:ip:{client_ip}", limit=REGISTRATIONS_PER_IP, window=REGISTRATION_WINDOW
        )
        user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
        self.session.add(user)
        try:
            self.session.flush()
        except IntegrityError as exc:
            self.session.rollback()
            if "uq_users_email" in str(exc.orig):
                raise ConflictError("An account with this email already exists") from exc
            raise
        return self._start_session(user, replaced_token)

    def login(
        self, data: LoginRequest, *, client_ip: str, replaced_token: str | None
    ) -> AuthenticatedSession:
        """Sign in. This ends the session that the browser had before."""
        # Count attempts before checking the password, so parallel requests can't slip through.
        account_key = f"login:account:{data.email}"
        self.rate_limiter.hit(f"login:ip:{client_ip}", limit=LOGINS_PER_IP, window=LOGIN_WINDOW)
        self.rate_limiter.hit(account_key, limit=LOGINS_PER_ACCOUNT, window=LOGIN_WINDOW)

        user = self.session.scalar(select(User).where(User.email == data.email))
        password_ok = verify_password(data.password, user.password_hash if user else None)
        if user is None or not password_ok:
            raise AuthenticationError("Incorrect email or password")
        self.rate_limiter.reset(account_key)

        self.session.execute(
            delete(UserSession).where(
                UserSession.user_id == user.id, UserSession.expires_at <= datetime.now(UTC)
            )
        )
        return self._start_session(user, replaced_token)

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
        self._delete_session(token)
        self.session.commit()

    def _delete_session(self, token: str | None) -> None:
        if token:
            self.session.execute(
                delete(UserSession).where(UserSession.token_hash == hash_token(token))
            )

    def _start_session(self, user: User, replaced_token: str | None) -> AuthenticatedSession:
        # The browser is about to lose this token, so nobody could sign it out later.
        self._delete_session(replaced_token)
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
