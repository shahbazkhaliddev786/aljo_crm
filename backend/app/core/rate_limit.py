import logging
from datetime import timedelta
from functools import lru_cache

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from app.core.config import get_settings
from app.core.exceptions import TooManyRequestsError

logger = logging.getLogger(__name__)


class RateLimiter:
    """Counts attempts in Redis, in windows that start with the first attempt."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    def hit(self, key: str, *, limit: int, window: timedelta) -> None:
        """Count an attempt, and raise an error if it goes over the limit."""
        name = f"rate_limit:{key}"
        try:
            # One transaction, so a counter can never be left without an expiry.
            with self.redis.pipeline(transaction=True) as pipeline:
                pipeline.set(name, 0, ex=window, nx=True)
                pipeline.incr(name)
                pipeline.ttl(name)
                _, count, retry_after = pipeline.execute()
        except RedisError:
            # Keep sign-in working during a Redis outage. The error log should raise an alert.
            logger.exception("Rate limiting is unavailable")
            return
        if count > limit:
            raise TooManyRequestsError(
                "Too many attempts. Please try again later.", retry_after=max(retry_after, 1)
            )

    def reset(self, key: str) -> None:
        try:
            self.redis.delete(f"rate_limit:{key}")
        except RedisError:
            logger.exception("Rate limiting is unavailable")


def create_rate_limiter(redis_url: str) -> RateLimiter:
    # Redis retries with growing delays by default, which would slow every sign-in in an outage.
    return RateLimiter(
        Redis.from_url(
            redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
            retry=Retry(NoBackoff(), retries=0),
        )
    )


@lru_cache
def get_rate_limiter() -> RateLimiter:
    return create_rate_limiter(str(get_settings().redis_url))
