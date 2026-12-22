# PostgreSQL schema

[Architecture](architecture.md) · [SQLAlchemy models](../backend/app/models/) · [Alembic revisions](../backend/alembic/versions/)

The diagram covers the nine application tables. Each table has a UUID primary key named `id` except `inbox_agents`, which has a composite primary key. A circle marks an optional relationship and a fork marks many rows.

```mermaid
erDiagram
    users ||--o{ inbox_agents : user_id
    inboxes ||--o{ inbox_agents : inbox_id
    inboxes ||--o{ pre_chat_fields : inbox_id
    inboxes ||--o{ visitors : inbox_id
    visitors ||--o{ visitor_sessions : visitor_id
    inboxes ||--o{ conversations : inbox_id
    visitors ||--o{ conversations : visitor_id
    users o|--o{ conversations : assigned_to
    conversations ||--o{ messages : conversation_id
    users o|--o{ messages : sender_user_id
    visitors o|--o{ messages : sender_visitor_id
    conversations ||--o{ conversation_activities : conversation_id
    users o|--o{ conversation_activities : actor_id
    users o|--o{ conversation_activities : previous_agent_id
    users o|--o{ conversation_activities : target_agent_id
```

## Tables and constraints

All tables include `created_at`. The following list summarizes the domain columns. Foreign key names match the relationship labels above.

| Table | Stored data and constraints |
| --- | --- |
| `users` | Staff name, unique email, password hash, role (`admin` or `agent`), `is_active`, `all_inbox_access`, positive `max_open_chats` and `updated_at`. |
| `inboxes` | Name, website URL, allowed origin array, unique public widget key, greeting, theme color, active flag, automatic assignment flag, pre-chat flag and `updated_at`. |
| `inbox_agents` | Explicit access grants. Primary key `(inbox_id, user_id)` prevents duplicate memberships. Global access can exist without a membership row. |
| `pre_chat_fields` | Inbox, label, type (`text`, `email`, `phone`, `dropdown`, `textarea`), required flag, JSONB options, nonnegative position and `updated_at`. Display order is position then ID. |
| `visitors` | Inbox, optional name, email and phone, JSONB `pre_chat_answers` and `updated_at`. Answers use labels as keys. Keep labels unique within each inbox. |
| `visitor_sessions` | Visitor, expiration timestamp and revocation flag. A visitor can have multiple sessions. |
| `conversations` | Inbox, visitor, nullable assignee, status (`open`, `pending`, `resolved`), last message time, resolution time and `updated_at`. A new chat creates a new row for the same visitor. |
| `messages` | Conversation, sender type, optional user and visitor references, sender name snapshot, text content and client-generated UUID. Unique `(conversation_id, client_message_id)` protects retries. |
| `conversation_activities` | Conversation, event type, optional actor, previous and target staff references, and optional internal note. Events include `assigned`, `transferred`, `resolved`, `reopened` and `responder_changed`. |

## Integrity and lifecycle

- The service checks that a visitor owns the conversation and belongs to its inbox. Assignment and message writes lock the conversation during conflicting changes.
- Removing a user clears nullable assignee, message sender and activity staff references. The stored sender name remains. Explicit membership rows cascade on user or inbox deletion.
- Pre-chat fields and visitors reference their inbox with cascade deletion. Sessions cascade with a visitor. Activities cascade with a conversation. Conversation and message references without a cascade can still prevent deletion.
- Presence, assignment rotation and Pub/Sub delivery state live outside these tables. PostgreSQL stores the message history used for recovery.

Inspect the running schema without applying migrations manually.

```powershell
docker compose exec backend-1 alembic current
docker compose exec backend-1 alembic heads
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt"'
```
