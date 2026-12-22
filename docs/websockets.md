# WebSocket protocol

[Setup](../README.md) · [HTTP authentication](api.md) · [Connection handler](../backend/app/websockets/websocket.py) · [Message schema](../backend/app/schemas/message.py)

## Connect

Open one connection for the selected conversation. Use the UUID returned by the conversations API and the raw JWT from staff login or visitor session creation.

```text
ws://localhost:8080/api/v1/ws/conversations/{conversation_id}?token={url_encoded_jwt}
```

Use `wss://` when the API runs over HTTPS. Do not include the `Bearer` prefix in the query. Treat the entire URL as sensitive, including in logs, browser screenshots and test output. The widget key cannot authenticate a socket.

The server authenticates before accepting the upgrade. Staff require inbox access. A visitor JWT must belong to a valid session and match both the conversation's visitor and inbox. A rejected handshake can appear as HTTP 403 or browser code 1006. A policy failure after acceptance can close the connection with code 1008. Check credentials and permissions before retrying.

## Events

Each text frame contains one JSON object. Only `send_message` is accepted from clients.

| Event | Direction | Meaning |
| --- | --- | --- |
| `send_message` | Client → server | Request a new message or retry an unconfirmed send. |
| `new_message` | Server → authorized conversation sockets | A committed message. The sender also receives this as confirmation. |
| `message_saved` | Server → sender only | The same message already exists, or the server saved it but could not use its normal Redis delivery path. |
| `conversation_status` | Server → authorized conversation sockets | The conversation entered or left `resolved`. |
| `conversation_activity` | Server → authorized staff only | Internal timeline information. Never render this in a visitor client. |
| `error` | Server → sender only | Rejected request or save error. The description is in `message`. |

### Send and acknowledge

Generate a new UUID per logical message, for example with `crypto.randomUUID()`. The conversation comes from the URL and the sender comes from the token. Supply 1–5,000 characters of nonblank content.

```json
{
  "event": "send_message",
  "client_message_id": "eaaf5242-964b-41ab-87bc-adde20b47727",
  "content": "Can you help with my order?"
}
```

Example confirmation for the first successful send:

```json
{
  "event": "new_message",
  "data": {
    "id": "120b8869-18fb-410a-a1da-864711abc903",
    "conversation_id": "b83f743a-d782-43fc-9da8-bc2da93586e6",
    "sender_type": "visitor",
    "sender_user_id": null,
    "sender_visitor_id": "6746f733-bcf4-44c6-a919-fe73386fddc7",
    "sender_name": "Anonymous",
    "content": "Can you help with my order?",
    "client_message_id": "eaaf5242-964b-41ab-87bc-adde20b47727",
    "created_at": "2026-12-22T08:51:00Z"
  }
}
```

For `message_saved`, only the event name changes. The same saved row and IDs are returned. Staff messages use `sender_type: "staff"` with a staff user ID and null visitor ID. Render message content as text. A saved message confirms persistence, not that the other participant has read it.

### Status and staff activity

```json
{
  "event": "conversation_status",
  "data": {
    "conversation_id": "b83f743a-d782-43fc-9da8-bc2da93586e6",
    "status": "resolved"
  }
}
```

When resolved, the widget hides the composer and offers **New conversation**. The backend rejects new visitor replies to that chat. A new chat keeps the visitor session and replaces the stored conversation ID. A transition out of `resolved` can carry `open` or `pending`. Direct transitions between `open` and `pending` do not emit this event.

Example private transfer activity:

```json
{
  "event": "conversation_activity",
  "data": {
    "id": "e9eb120b-2a59-46a3-a127-6cac07e23c16",
    "conversation_id": "b83f743a-d782-43fc-9da8-bc2da93586e6",
    "actor_id": "05edb617-af83-493c-9321-c7884c733728",
    "previous_agent_id": null,
    "target_agent_id": "52133b6b-f82a-4e81-b69b-639ea72da054",
    "event_type": "transferred",
    "note": "Please check the delivery address.",
    "created_at": "2026-12-22T08:52:00Z"
  }
}
```

The timeline also stores `assigned`, `resolved`, `reopened` and `responder_changed`. Existing activity producers notify local staff connections or persist history only. Refresh the staff timeline to recover missing activity.

### Errors and retry rules

```json
{"event":"error","message":"This conversation is closed."}
```

- Errors have no client message ID. Keep at most one unconfirmed send per socket.
- If confirmation is lost, reconnect with backoff and fetch history after subscribing. Use `GET /api/v1/conversations/{conversation_id}/messages` for staff or `GET /api/v1/widget/conversations/{conversation_id}/messages` for visitors.
- Merge by server `id`. Match a pending send by `client_message_id`. Retry unchanged content with the **same** client ID only when still unconfirmed. Reusing an ID for different content or another sender returns `Client message ID already used`.
- Close the old socket when switching conversations. Typing events, unread counters and read receipts are not part of this protocol.

## Two-instance delivery test

Use two WebSocket client sessions and a disposable open conversation. Obtain the visitor JWT and conversation ID from the [visitor smoke test](api.md#visitor-smoke-test) and a staff JWT from Swagger. Keep all tokens local.

1. Connect the visitor to `ws://localhost:8000/api/v1/ws/conversations/{conversation_id}?token={visitor_jwt}` and an authorized staff user to the same path on port `8001` with the staff JWT. These test ports force different processes.
2. Send the sample `send_message` frame with a fresh client ID. Both clients should receive one `new_message` with the same server ID.
3. Repeat the exact frame. Only the sender should receive `message_saved`. Check HTTP history for a single saved row.
4. Send a staff reply using a new ID. Disconnect the visitor, send one more reply, reconnect and retrieve history. Check that both replies appear once after merging.
5. Repeat using port `8080` to verify the Nginx upgrade path. Two connections through Nginx alone do not prove that different instances handled them.

For a test conversation, monitor only its public Redis channel. The channel contains message text. Do not share its output.

```powershell
$id = Read-Host 'Test conversation UUID'
docker compose exec redis redis-cli SUBSCRIBE "chat:public:$id"
```

Redis uses a separate envelope with top-level `conversation_id`, `event` and `data`. The subscriber checks the event against its channel. Only the WebSocket frame shapes above are sent to clients. Keep Redis private because Redis channel names alone do not authorize subscribers.
