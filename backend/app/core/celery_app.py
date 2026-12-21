from celery import Celery

from app.core.config import settings


celery_app = Celery(
    "live_chat",
    broker=settings.REDIS_URL,
    include=["app.tasks.assignment_tasks"],
)

ASSIGNMENT_TASK = "assignment.assign_waiting_conversations"
ASSIGNMENT_QUEUE = "assignment"
ASSIGNMENT_INTERVAL = 2

celery_app.conf.update(
    broker_connection_retry_on_startup=True,
    task_routes={ASSIGNMENT_TASK: {"queue": ASSIGNMENT_QUEUE}},
    beat_schedule={
        "assign-waiting-conversations": {
            "task": ASSIGNMENT_TASK,
            "schedule": ASSIGNMENT_INTERVAL,
            "options": {"expires": ASSIGNMENT_INTERVAL},
        },
    },
)
