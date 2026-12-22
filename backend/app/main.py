import asyncio
import socket
import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.datastructures import Headers
from sqlalchemy import select, text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.models.inbox import Inbox
from app.utils.origin_helpers import validate_origins
from app.core.redis import redis_client

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.agents import router as agents_router
from app.api.v1.endpoints.inboxes import router as inboxes_router
from app.api.v1.endpoints import conversations

from app.api.v1.endpoints import widget
from app.api.v1.endpoints import presence
from app.websockets import websocket
from app.websockets.subscriber import subscribe

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ready = asyncio.Event()
    task = asyncio.create_task(subscribe(ready), name="chat-subscriber")
    app.state.chat_subscriber = task
    try:
        await ready.wait()
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await redis_client.aclose()
        await engine.dispose()


app = FastAPI(title="Live Chat Support Platform", version="1.0.0", lifespan=lifespan)


class PlatformCORS:
    def __init__(self, app):
        self.app = app
        self.dashboard = CORSMiddleware(
            app,
            allow_origins=validate_origins(settings.DASHBOARD_ORIGINS),
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/v1/widget/"):
            return await self.dashboard(scope, receive, send)

        origin = Headers(scope=scope).get("origin")
        if not origin:
            return await self.app(scope, receive, send)

        # Preflights carry neither the session body nor the visitor token.
        # The actual endpoints also check the specific inbox.
        async with AsyncSessionLocal() as db:
            allowed = await db.scalar(
                select(Inbox.id)
                .where(Inbox.is_active, Inbox.allowed_origins.any(origin))
                .limit(1)
            )

        cors = CORSMiddleware(
            self.app,
            allow_origins=[origin] if allowed else [],
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
        )
        await cors(scope, receive, send)


app.add_middleware(PlatformCORS)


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
