"""Send generated requests to every endpoint and compare the responses with the API schema."""

from unittest.mock import create_autospec

import pytest
import schemathesis
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, settings
from schemathesis.specs.openapi.checks import positive_data_acceptance

from app.core.rate_limit import RateLimiter, get_rate_limiter
from app.main import app
from app.routers.dependencies import SESSION_COOKIE

pytestmark = pytest.mark.security

schema = schemathesis.openapi.from_asgi("/openapi.json", app=app)


@schema.parametrize()
@settings(
    max_examples=50,
    deadline=None,
    # Examples share one signed-in user and one transaction, which is rolled back at the end.
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
def test_responses_match_the_schema(case: schemathesis.Case, user_client: TestClient) -> None:
    # Without this, most sign-in requests would be turned away before reaching the real code.
    app.dependency_overrides[get_rate_limiter] = lambda: create_autospec(RateLimiter, instance=True)
    # Use a working session, except where the example deliberately leaves the cookie out.
    if SESSION_COOKIE in case.cookies:
        case.cookies[SESSION_COOKIE] = user_client.cookies[SESSION_COOKIE]
    # JSON Schema can't express every rule, such as refusing blank names or reserved email domains,
    # so some requests that look valid are rightly rejected.
    case.call_and_validate(excluded_checks=[positive_data_acceptance])
