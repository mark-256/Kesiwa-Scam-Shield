import redis


def get_redis_client(url: str = "redis://localhost:6379/0") -> redis.Redis:
    return redis.from_url(url, decode_responses=True)