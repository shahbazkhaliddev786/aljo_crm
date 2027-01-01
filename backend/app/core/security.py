import hashlib
import secrets
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_hasher = PasswordHasher()
# Each hash uses 64 MiB, so this caps what a burst of requests can use at 256 MiB.
_hashing_slots = BoundedSemaphore(4)
# Checked when an account doesn't exist, so that login takes the same time either way.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    with _hashing_slots:
        return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        with _hashing_slots:
            _hasher.verify(password_hash or _DUMMY_HASH, password)
    except VerifyMismatchError:
        return False
    return password_hash is not None


def generate_token() -> str:
    """Create an opaque token: 256 random bits that carry no information."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a token for storage. Tokens are random, so a fast hash is enough."""
    return hashlib.sha256(token.encode()).hexdigest()
