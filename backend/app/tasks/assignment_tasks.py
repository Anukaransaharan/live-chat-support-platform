import asyncio
import logging

from celery.signals import after_task_publish, worker_shutdown
from redis import Redis
from sqlalchemy import text

from app.core.celery_app import ASSIGNMENT_QUEUE, ASSIGNMENT_TASK, celery_app
from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.redis import redis_client
from app.services.assignment_service import assign_waiting_conversations


logger = logging.getLogger(__name__)
# The solo worker reuses one event loop for both async connection pools.
runner = asyncio.Runner()

async def run_assignment():
    # Hold the lock separately because the assignment service commits per conversation.
    async with engine.begin() as connection:
        acquired = await connection.scalar(
            text("SELECT pg_try_advisory_xact_lock(hashtext('live_chat.assignment'))")
        )
        if not acquired:
            return

        async with AsyncSessionLocal() as db:
            await assign_waiting_conversations(db)


@celery_app.task(name=ASSIGNMENT_TASK, ignore_result=True)
def assign_conversations():
    try:
        runner.run(run_assignment())
    except Exception:
        logger.exception("Automatic conversation assignment failed")
        raise


async def close_connections():
    try:
        await redis_client.aclose()
    finally:
        await engine.dispose()


@worker_shutdown.connect
def shutdown_assignment_worker(**kwargs):
    try:
        runner.run(close_connections())
    finally:
        runner.close()
