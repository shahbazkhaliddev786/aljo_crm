import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine

from app.models import Base

pytestmark = pytest.mark.integration


def test_migrations_match_models(engine: Engine) -> None:
    """Fail if a model changed without a migration."""
    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
