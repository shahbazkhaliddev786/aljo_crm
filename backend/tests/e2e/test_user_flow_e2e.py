"""A user's whole journey on a running server.

This creates accounts that it can't delete, so don't run it against production.
"""

import uuid

import pytest
from httpx2 import Client

pytestmark = pytest.mark.e2e

AUTH = "/api/v1/auth"
CONTACTS = "/api/v1/contacts"
COOKIE = "aljo_session"


def test_user_journey(live_client: Client) -> None:
    email = f"e2e-{uuid.uuid4()}@example.com"
    password = str(uuid.uuid4())

    with Client(base_url=live_client.base_url, timeout=10) as client:
        # Register, which also signs in.
        account = {"name": "Ada", "email": email, "password": password}
        registered = client.post(f"{AUTH}/register", json=account)
        assert registered.status_code == 201, registered.text
        assert client.get(f"{AUTH}/me").json() == registered.json()

        # Add a contact, change it and find it in the list.
        body = {"first_name": "Grace", "last_name": "Hopper", "email": "grace@example.com"}
        contact = client.post(CONTACTS, json=body)
        assert contact.status_code == 201, contact.text
        url = f"{CONTACTS}/{contact.json()['id']}"
        updated = client.patch(url, json={"company": "US Navy"})
        assert updated.json()["company"] == "US Navy"
        assert client.get(CONTACTS).json()["items"] == [updated.json()]
        assert client.post(CONTACTS, json=body).status_code == 409

        # Sign out. The old token stops working, even for someone who copied it.
        token = client.cookies[COOKIE]
        assert client.post(f"{AUTH}/logout").status_code == 204
        copied = client.get(url, headers={"cookie": f"{COOKIE}={token}"})
        assert copied.status_code == 401

        # Sign back in and delete the contact.
        credentials = {"email": email, "password": password}
        assert client.post(f"{AUTH}/login", json=credentials).status_code == 200
        assert client.delete(url).status_code == 204
        assert client.get(CONTACTS).json()["total"] == 0
