# HTTP API

[Swagger UI](http://localhost:8080/docs) · [Live OpenAPI JSON](http://localhost:8080/openapi.json) · [Offline schema](openapi.json) · [ReDoc](http://localhost:8080/redoc) · [WebSockets](websockets.md)

The local API base is `http://localhost:8080/api/v1`. Nginx forwards requests to either FastAPI instance. Health checks use `/api/health/live` and `/api/health/ready` outside the version prefix.

## Sign in with Swagger

1. Expand **POST /api/v1/auth/login**, choose **Try it out** and submit the JSON body below with your [seeded credentials](../README.md#1-configure-the-first-admin).
2. Copy the returned `access_token`. Click **Authorize** and enter the token alone in the HTTP bearer field. Swagger adds the prefix.
3. Execute **GET /api/v1/auth/me** and check the returned user ID and role. Use a visitor token instead when testing protected widget routes. Clear authorization when finished.

```json
{
  "email": "admin@example.com",
  "password": "replace-with-your-seeded-password"
}
```

For an HTTP client, send `Authorization: Bearer <access_token>` and use `Content-Type: application/json` for JSON bodies. A public widget key identifies an inbox. Only the session response provides the visitor bearer token.

## Endpoint index

All paths in these tables are relative to `/api/v1`. The OpenAPI schema contains the request models, query parameters and response types. The access column describes the server-side role and ownership checks.

| Method | Path | Access and purpose |
| --- | --- | --- |
| POST | `/auth/login` | Public. Exchange staff credentials for a JWT. |
| GET | `/auth/me` | Staff. Return the current user. |
| GET, PATCH | `/presence/me` | Agent. Read or set `{"status":"online"}`, `busy` or `offline`. |
| GET, POST | `/agents` | Admin. List or create agents. |
| GET, PATCH, DELETE | `/agents/{agent_id}` | Admin. Read, edit or delete an agent. |
| PATCH | `/agents/{agent_id}/status` | Admin. Set `is_active`. |
| GET | `/agents/{agent_id}/inboxes` | Admin. List accessible inboxes. |
| GET, POST | `/inboxes` | Staff list accessible inboxes. Only admins create them. |
| GET, PATCH | `/inboxes/{inbox_id}` | Admin. Read or edit configuration, including `pre_chat_enabled`. |
| PATCH | `/inboxes/{inbox_id}/status` | Admin. Set `is_active`. |
| GET | `/inboxes/{inbox_id}/snippet` | Admin. Retrieve the public integration script. |
| GET, POST | `/inboxes/{inbox_id}/agents` | Admin. List members or add one with `{"user_id":"<UUID>"}`. |
| DELETE | `/inboxes/{inbox_id}/agents/{agent_id}` | Admin. Remove explicit access. |
| GET, POST | `/inboxes/{inbox_id}/fields` | Admin. List or create form fields. |
| PATCH, DELETE | `/inboxes/{inbox_id}/fields/{field_id}` | Admin. Edit, reorder via `position`, or remove a field. |

### Staff conversations

These operations require a staff token and access to the conversation's inbox.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/conversations` | Filter by `scope` (`mine`, `unassigned`, default `all`), `inbox_id` and `status`. |
| GET | `/conversations/{conversation_id}/messages` | Read message history. |
| GET | `/conversations/{conversation_id}/pre-chat-answers` | Retrieve label/value pairs for the details panel. |
| GET | `/conversations/{conversation_id}/transfer-targets` | List eligible staff. Exclude the current assignee in the UI. |
| POST | `/conversations/{conversation_id}/transfer` | Supply `target_user_id` and optional private `note` of up to 2,000 characters. |
| PATCH | `/conversations/{conversation_id}/status` | Send `{"status":"resolved"}`. Other values are `open` and `pending`. Use `open` to reopen. |
| GET | `/conversations/{conversation_id}/activities` | Staff-only activity timeline and notes. |

### Visitor widget

| Method | Path | Access and purpose |
| --- | --- | --- |
| GET | `/widget/config/{widget_key}` | Public key and allowed page origin. Returns theme, greeting and form settings. |
| POST | `/widget/sessions` | Public key and allowed page origin. Creates the visitor and session. Returns a token and expiry. |
| GET, POST | `/widget/conversations` | Visitor JWT. List owned conversations or create a new one without a body. |
| GET | `/widget/conversations/{conversation_id}/messages` | Visitor JWT and conversation ownership. Read history. |

## Visitor smoke test

This PowerShell example **creates a visitor and a conversation**. Use a test inbox with pre-chat disabled and `http://localhost:3000` in its allowed origins. For enabled forms, supply answers keyed by the configured field labels. Browsers control the Origin header, so use the actual embedding page or this command-line client for origin checks.

```powershell
$api = 'http://localhost:8080/api/v1'
$key = Read-Host 'Public widget key from the inbox snippet'
$headers = @{ Origin = 'http://localhost:3000' }
Invoke-RestMethod "$api/widget/config/$key" -Headers $headers
$body = @{ widget_key = $key; answers = @{} } | ConvertTo-Json
$session = Invoke-RestMethod "$api/widget/sessions" -Method Post -Headers $headers -ContentType 'application/json' -Body $body
$headers.Authorization = "Bearer $($session.access_token)"
$chat = Invoke-RestMethod "$api/widget/conversations" -Method Post -Headers $headers
$chat.id
Invoke-RestMethod "$api/widget/conversations/$($chat.id)/messages" -Headers $headers
```

Expect a conversation UUID and initially empty history. Send messages over the [WebSocket](websockets.md) and repeat the last command to confirm persistence.

## Errors and schema maintenance

Inspect the response's `detail` field. Common outcomes include 401 for invalid credentials, 403 for denied access or origins, 404 for a missing resource, 409 for a conflicting transfer and 422 for invalid fields. An unapproved browser origin can also cause a CORS error that hides the response body.

To refresh the offline schema after changing HTTP routes, run this from the repository root against the updated local API.

```powershell
curl.exe --fail --silent --show-error http://localhost:8080/openapi.json | python -m json.tool --indent 2 - docs/openapi.json
```
