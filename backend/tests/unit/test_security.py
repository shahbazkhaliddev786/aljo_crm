import pytest

from app.core.security import generate_token, hash_password, hash_token, verify_password

pytestmark = pytest.mark.unit


def test_password_hashing() -> None:
    first, second = hash_password("correct horse"), hash_password("correct horse")

    assert first != second  # Each hash has its own salt.
    assert verify_password("correct horse", first)
    assert not verify_password("wrong horse", first)


def test_a_missing_account_never_verifies() -> None:
    assert not verify_password("anything", None)


def test_tokens_are_unique_and_hash_consistently() -> None:
    first, second = generate_token(), generate_token()

    assert first != second
    assert len(first) == 43  # 256 bits in URL-safe base64
    assert hash_token(first) == hash_token(first) != hash_token(second)
