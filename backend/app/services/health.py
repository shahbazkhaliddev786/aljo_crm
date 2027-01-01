import logging

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.health import ReadinessRead

logger = logging.getLogger(__name__)


class HealthService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def readiness(self) -> ReadinessRead:
        database = self._database_is_up()
        redis = self._redis_is_up()
        return ReadinessRead(
            status="ok" if database and redis else "unavailable", database=database, redis=redis
        )

    def _database_is_up(self) -> bool:
        try:
            self.session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("Database readiness check failed")
            return False
        return True

    def _redis_is_up(self) -> bool:
        try:
            with Redis.from_url(
                str(get_settings().redis_url), socket_connect_timeout=2, socket_timeout=2
            ) as client:
                client.ping()
        except RedisError:
            logger.exception("Redis readiness check failed")
            return False
        return True
