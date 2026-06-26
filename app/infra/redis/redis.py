# app/infra/redis/redis.py

from redis.asyncio import Redis, ConnectionPool
from app.settings import settings

_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            settings.redis_url,
            max_connections=20,
            decode_responses=True,
        )
    return _pool


def get_redis() -> Redis:
    return Redis(connection_pool=get_pool())


async def close_pool() -> None:
    print("closing redis connections")
    global _pool
    if _pool is not None:
        await _pool.disconnect()
        _pool = None
    print("redis connections closed!")