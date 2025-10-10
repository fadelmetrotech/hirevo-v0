# scripts/push_test_task.py
from celery_app import celery

res = celery.send_task("tasks.ping", kwargs={"payload": {"hello": "world"}})
print("Task ID:", res.id)
print("Result (wait):", res.get(timeout=10))
