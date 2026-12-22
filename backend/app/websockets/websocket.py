import logging
from contextlib import suppress
from json import JSONDecodeError
from uuid import UUID
from fastapi import HTTPException, WebSocket
from fastapi import APIRouter, WebSocketDisconnect, WebSocketException
from pydantic import ValidationError
from app.core.database import AsyncSessionLocal
from app.schemas.message import MessageCreate, MessageResponse
from app.services.message_service import send_message
from app.websockets.pubsub import publish_event
from app.websockets.staff_activity import staff_connections
from app.websockets.authentication import authenticate_websocket, check_websocket_access

logger = logging.getLogger(__name__)
active_connections: dict[UUID, set[WebSocket]] = {}

router = APIRouter(tags=["WebSocket"])


async def connect(conversation_id: UUID, websocket: WebSocket):
    await websocket.accept()

    if conversation_id not in active_connections:
        active_connections[conversation_id] = set()

    active_connections[conversation_id].add(websocket)


def disconnect(conversation_id: UUID, websocket: WebSocket):
    staff = staff_connections.get(conversation_id)
    if staff is not None:
        staff.discard(websocket)
        if not staff:
            staff_connections.pop(conversation_id, None)

    connections = active_connections.get(conversation_id)

    if connections is not None:
        connections.discard(websocket)

        if not connections:
            active_connections.pop(conversation_id, None)


async def broadcast(conversation_id: UUID, data: dict):
    connections = active_connections.get(conversation_id, set()).copy()

    for websocket in connections:
        try:
            async with AsyncSessionLocal() as db:
                sender, kind = await authenticate_websocket(websocket.query_params["token"], db)
                await check_websocket_access(conversation_id, sender, kind, db)
            await websocket.send_json(data)
        except WebSocketException:
            disconnect(conversation_id, websocket)
            with suppress(RuntimeError, OSError):
                await websocket.close(code=1008)
        except (RuntimeError, OSError):
            disconnect(conversation_id, websocket)
        except Exception:
            logger.exception("Could not deliver event for %s", conversation_id)


@router.websocket("/ws/conversations/{conversation_id}")
async def conversation_websocket(
    websocket: WebSocket, conversation_id: UUID, token: str
):
    try:
        async with AsyncSessionLocal() as db:

            sender, sender_type = await authenticate_websocket(token, db)

            await check_websocket_access(conversation_id, sender, sender_type, db)

        await connect(conversation_id, websocket)
        if sender_type == "staff":
            staff_connections.setdefault(conversation_id, set()).add(websocket)

        while True:
            try:
                data = await websocket.receive_json()
            except (JSONDecodeError, KeyError):
                await websocket.send_json({"event": "error", "message": "Invalid JSON"})
                continue

            if not isinstance(data, dict) or not data.get("event"):
                await websocket.send_json({"event": "error", "message": "Missing event"})
                continue

            if data["event"] != "send_message":
                await websocket.send_json({"event": "error", "message": "Unsupported event"})
                continue

            try:
                message = MessageCreate.model_validate(data)
            except ValidationError:
                await websocket.send_json({"event": "error", "message": "Invalid message data"})
                continue

            try:
                async with AsyncSessionLocal() as db:
                    sender, sender_type = await authenticate_websocket(token, db)
                    saved, is_new = await send_message(
                        conversation_id, message, sender, sender_type, db
                    )
                    response = MessageResponse.model_validate(saved)
            except WebSocketException:
                raise
            except HTTPException as error:
                await websocket.send_json({"event": "error", "message": error.detail})
                continue
            except Exception:
                await websocket.send_json(
                    {"event": "error", "message": "Unable to save message"}
                )
                continue

            payload = response.model_dump(mode="json")
            # send_message has committed. Only the subscriber fans out new messages.
            published = is_new and await publish_event(conversation_id, "new_message", payload)
            if not published or websocket.app.state.chat_subscriber.done():
                await websocket.send_json({"event": "message_saved", "data": payload})

    except WebSocketException as error:
        await websocket.close(code=error.code, reason=error.reason)

    except WebSocketDisconnect:
        pass

    finally:
        disconnect(conversation_id, websocket)
