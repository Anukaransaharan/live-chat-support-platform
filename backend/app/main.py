import socket
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.core.database import engine
from app.core.redis import redis_client


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()


app = FastAPI(
    title="Live Chat Support Platform",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    return {
        "message": "Hot reloading is working!",
        "instance": socket.gethostname()
    }


@app.get("/api/health/live")
async def health_check():
    return {
        "status": "healthy",
        "instance": socket.gethostname()
    }


@app.get("/api/health/ready")
async def readiness_check():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

    except Exception:
        logger.exception("PostgreSQL connection failed")

        raise HTTPException(
            status_code=503,
            detail="PostgreSQL unavailable"
        )

    try:
        await redis_client.ping()

    except Exception:
        logger.exception("Redis connection failed")

        raise HTTPException(
            status_code=503,
            detail="Redis unavailable"
        )

    return {
        "status": "ready",
        "postgres": "connected",
        "redis": "connected",
        "instance": socket.gethostname()
    }