import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.contact import ContactCreate, ContactUpdate

pytestmark = pytest.mark.unit

ADA = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}
ACCOUNT = {"name": "Ada", "email": "ada@example.com", "password": "a" * 12}


def test_text_is_trimmed_and_email_is_lowercased() -> None:
    contact = ContactCreate.model_validate(
        ADA | {"first_name": " Ada ", "email": "Ada@Example.COM", "company": " Analytical "}
    )
    assert (contact.first_name, contact.email) == ("Ada", "ada@example.com")
    assert contact.company == "Analytical"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("first_name", "a" * 101),
        ("last_name", " "),
        ("email", "ada@"),
        ("phone", "1" * 51),
        ("phone", ""),
        ("company", "a" * 201),
        ("company", "a\0b"),
    ],
)
def test_contact_rejects_invalid_values(field: str, value: str) -> None:
    with pytest.raises(ValidationError) as error:
        ContactCreate.model_validate(ADA | {field: value})
    assert [item["loc"] for item in error.value.errors()] == [(field,)]


@pytest.mark.parametrize("field", ["first_name", "last_name", "email"])
def test_update_can_omit_required_fields_but_not_clear_them(field: str) -> None:
    assert ContactUpdate().model_dump(exclude_unset=True) == {}
    with pytest.raises(ValidationError, match=f"{field} cannot be null"):
        ContactUpdate.model_validate({field: None})


def test_update_errors_name_only_the_field() -> None:
    with pytest.raises(ValidationError) as error:
        ContactUpdate.model_validate({"first_name": " "})
    assert [item["loc"] for item in error.value.errors()] == [("first_name",)]


def test_update_can_clear_optional_fields() -> None:
    update = ContactUpdate.model_validate({"phone": None})
    assert update.model_dump(exclude_unset=True) == {"phone": None}


@pytest.mark.parametrize(("length", "valid"), [(11, False), (12, True), (128, True), (129, False)])
def test_new_password_length(length: int, valid: bool) -> None:
    data = ACCOUNT | {"password": "a" * length}
    if valid:
        RegisterRequest.model_validate(data)
    else:
        with pytest.raises(ValidationError):
            RegisterRequest.model_validate(data)


def test_login_accepts_passwords_shorter_than_the_current_minimum() -> None:
    """Otherwise raising the minimum would lock out existing accounts."""
    LoginRequest.model_validate({"email": "ada@example.com", "password": "short"})
