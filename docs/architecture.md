# Architecture

[Setup](../README.md) · [Schema](database.md) · [HTTP API](api.md) · [WebSockets](websockets.md)

## Components and boundaries

The browser clients use one public API origin. Nginx balances HTTP requests and forwards WebSocket upgrades to either FastAPI instance. Each upgraded connection stays with the process that accepted it. A visitor and an agent in the same conversation can therefore be connected to different processes.

```mermaid
flowchart TB
    D["React staff dashboard · Vite 5173"] -->|HTTP and WebSocket| N
    W["Embedded widget · JavaScript and Shadow DOM"] -->|HTTP and WebSocket| N
    S["Widget static host · 3000"] -->|widget.js| W
    subgraph Stack["Docker Compose"]
        N["Nginx · 8080"] --> A["FastAPI · backend-1"]
        N --> B["FastAPI · backend-2"]
        A <-->|SQL| P[("PostgreSQL")]
        B <-->|SQL| P
        A <-->|Publish and subscribe| R[("Redis")]
        B <-->|Publish and subscribe| R
        T["Celery Beat"] -->|Scheduled assignment task| R
        R -->|Assignment queue| C["Celery worker"]
        C -->|Presence and rotation| R
        C -->|Assign and record activity| P
    end
```

| Component | Responsibility |
| --- | --- |
| [Dashboard](../dashboard/src/Dashboard.jsx) | Staff login, role-specific navigation, presence, management and the selected conversation. |
| [Widget](../widget/widget.js) | Inbox configuration, pre-chat answers, per-inbox visitor sessions, chat and history recovery. |
| [Nginx](../nginx/nginx.conf) | Round-robin upstream selection, HTTP/1.1 upgrades and forwarding of client and host headers. |
| [FastAPI](../backend/app/main.py) | Authentication, authorization, request validation, transactions, local socket registries and a Redis listener per process. |
| PostgreSQL | Durable conversation state, messages, users, visitors and staff activities. Alembic manages schema changes. |
| Redis | Temporary event delivery, agent presence, per-inbox assignment rotation and the Celery broker. Pub/Sub and task queues have different delivery semantics. |

## Request and assignment flow

1. **Staff** sign in with email and password. The dashboard restores a staff JWT through `GET /api/v1/auth/me`. Admins manage agents and inboxes. Agents see inboxes granted explicitly or through all-inbox access.
2. **Visitors** load a public inbox key. Configuration and session creation check the active inbox and the page's allowed origin. The session response contains a visitor JWT. Conversation creation uses that token and links the conversation to its visitor and inbox.
3. **Assignment** runs every two seconds through [Celery Beat](../backend/app/core/celery_app.py). The [worker](../backend/app/tasks/assignment_tasks.py) takes a PostgreSQL advisory lock to avoid overlapping runs. It checks open, unassigned conversations in creation order. Active inboxes with automatic assignment enabled use online agents with access and remaining open-chat capacity. Redis stores the last selected agent per inbox for rotation. A conditional database update prevents overwriting a concurrent assignment.
4. **Staff actions** change status or transfer a conversation through HTTP. Transfers validate the target's active account and inbox access. Internal notes belong to the staff activity timeline. Resolving a conversation blocks new visitor messages. Reopening restores replies. The widget can also create a separate conversation for the same visitor.

## Cross-instance message delivery

Suppose the visitor connects to backend-1 and the agent connects to backend-2.

```mermaid
sequenceDiagram
    participant V as Visitor
    participant A as FastAPI 1
    participant DB as PostgreSQL
    participant R as Redis
    participant B as FastAPI 2
    participant S as Staff
    V->>A: send_message with client_message_id
    A->>DB: Check access and save message
    DB-->>A: Commit succeeded
    A->>R: Publish new_message
    R-->>A: Public conversation event
    R-->>B: Public conversation event
    A-->>V: new_message confirms the send
    B-->>S: new_message
    V->>A: Retry same ID and content
    A->>DB: Find existing message
    A-->>V: message_saved, no second publication
```

The [message service](../backend/app/services/message_service.py) commits before publication. Each [subscriber](../backend/app/websockets/subscriber.py) validates the envelope, channel and payload. The receiving process checks local recipients' credentials and conversation access. The publishing process also waits for Redis delivery, avoiding a second local broadcast. A bounded cache tracks the last 4,096 message IDs per process. Database uniqueness provides durable retry protection.

**Failure behavior.** Redis Pub/Sub has no replay. If publication fails after commit, the sender can receive `message_saved` while peers miss the live event. Reconnecting clients fetch HTTP history and merge by message ID. A successful publish does not guarantee receipt. A listener that exits logs the failure and needs a process restart. The readiness endpoint checks database and Redis connectivity, not subscriber delivery.

**Current scope.** New messages and resolution/reopening events use shared public channels. Private channels are supported by the subscriber, but staff activity producers currently notify local sockets. Automatic assignments are persisted without a live broadcast. Other conversations, assignment changes and open-to-pending transitions can require a list or timeline refresh. The dashboard subscribes to the selected conversation only.
