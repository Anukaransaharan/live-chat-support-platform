import socket
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.core.database import engine


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="Live Chat Support Platform",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    return {
        "message": "Live Chat Support API is running",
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

        return {
            "status": "ready",
            "postgres": "connected",
            "instance": socket.gethostname()
        }

    except Exception:
        logger.exception("Database readiness check failed")

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )