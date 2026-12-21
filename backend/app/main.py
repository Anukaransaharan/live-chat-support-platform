import socket
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.core.database import engine
from app.core.redis import redis_client

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.agents import router as agents_router
from app.api.v1.endpoints.inboxes import router as inboxes_router
from app.api.v1.endpoints import conversations

from app.api.v1.endpoints import widget
from app.api.v1.endpoints import presence
from app.websockets import websocket

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()


app = FastAPI(title="Live Chat Support Platform", version="1.0.0", lifespan=lifespan)


@app.get("/")
async def root():
    return {"message": "Hot reloading is working!", "instance": socket.gethostname()}


@app.get("/api/health/live")
async def health_check():
    return {"status": "healthy", "instance": socket.gethostname()}


@app.get("/api/health/ready")
async def readiness_check():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

    except Exception:
        logger.exception("PostgreSQL connection failed")

        raise HTTPException(status_code=503, detail="PostgreSQL unavailable")

    try:
        await redis_client.ping()

    except Exception:
        logger.exception("Redis connection failed")

        raise HTTPException(status_code=503, detail="Redis unavailable")

    return {
        "status": "ready",
        "postgres": "connected",
        "redis": "connected",
        "instance": socket.gethostname(),
    }


# here start the main apis
app.include_router(auth_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1")
app.include_router(inboxes_router, prefix="/api/v1")
app.include_router(widget.router, prefix="/api/v1")
app.include_router(conversations.router, prefix="/api/v1")
app.include_router(websocket.router, prefix="/api/v1")
app.include_router(presence.router, prefix="/api/v1")
