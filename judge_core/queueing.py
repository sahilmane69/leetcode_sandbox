import os
from redis import Redis
from rq import Queue
queue = Queue("judge", connection=Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0")))
