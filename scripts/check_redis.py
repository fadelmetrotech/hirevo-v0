# scripts/check_redis.py
import os, redis
from settings import settings

url = os.getenv("REDIS_URL", settings.REDIS_URL or "redis://localhost:6379/0")
r = redis.Redis.from_url(url, decode_responses=True, ssl=url.startswith("rediss://"))

print("PING =>", r.ping())
print("??? Redis OK at", url)
