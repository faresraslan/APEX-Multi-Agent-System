"""Centralized Redis client lifecycle.

One :class:`RedisClient` is created during application startup and closed on
shutdown. No background queue is implemented here; this module only provides a
shared, connection-pooled client for future cache / coordination features.
"""

from __future__ import annotations

import redis

from app.core.config import Settings


class RedisClient:
    """Thin owner of a pooled synchronous ``redis.Redis`` client."""

    def __init__(self, url: str, *, socket_timeout: float = 2.0) -> None:
        self.client: redis.Redis = redis.Redis.from_url(
            url,
            socket_timeout=socket_timeout,
            socket_connect_timeout=socket_timeout,
            decode_responses=True,
            health_check_interval=30,
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> "RedisClient":
        return cls(
            settings.redis_url.get_secret_value(),
            socket_timeout=settings.redis_socket_timeout,
        )

    def ping(self) -> bool:
        return bool(self.client.ping())

    def close(self) -> None:
        self.client.close()
        self.client.connection_pool.disconnect()
