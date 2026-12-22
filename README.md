# Live Chat Support Platform

Visitors start a conversation through a JavaScript widget. Staff reply from a React dashboard, transfer conversations and resolve them. Admins configure inboxes, website origins, pre-chat fields and agent access. Two FastAPI instances share PostgreSQL and use Redis Pub/Sub to deliver messages across processes.

[Architecture and diagram](docs/architecture.md) · [Database schema](docs/database.md) · [HTTP API](docs/api.md) · [WebSocket protocol](docs/websockets.md)

## Run locally

Use Docker Desktop with Docker Compose **2.24.4 or newer** (the file uses `!override`), Node.js 22.12+ with npm, and Python 3 for the example static server. Run commands from the repository root in PowerShell.

| Component | Local address |
| --- | --- |
| Staff dashboard | [localhost:5173](http://localhost:5173) |
| Widget script | [localhost:3000/widget.js](http://localhost:3000/widget.js) |
| Nginx API and WebSocket entry point | [localhost:8080](http://localhost:8080) |
| Swagger UI / OpenAPI | [Interactive docs](http://localhost:8080/docs) · [JSON schema](http://localhost:8080/openapi.json) |
| Direct API ports for cross-instance tests | `localhost:8000` and `localhost:8001` |

Compose runs Nginx, two FastAPI instances, PostgreSQL, Redis, Celery Worker and Celery Beat. Start Vite and the static widget server separately. The root of port 8080 returns backend instance information.

### 1. Configure the first admin

On a fresh checkout, create a local environment file. Preserve an existing file.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Replace the example database password in **both** `POSTGRES_PASSWORD` and `DATABASE_URL`. Replace `JWT_SECRET_KEY` with a separate random value. Run this command twice to generate independent URL-safe values.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Review these three entries in `.env`. The email is an example login. Choose your own password before first startup.

```dotenv
ADMIN_NAME=Local Admin
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=replace-with-a-private-local-password
```

**Seeded credentials** use `ADMIN_EMAIL` and `ADMIN_PASSWORD` from the first successful seed. There is no universal password. [The seed script](backend/scripts/seed_admin.py) hashes the password and skips creation if an admin already exists. Changing the environment later does not reset that account. Keep `.env` private.

### 2. Start the backend

```powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://localhost:8080/api/health/ready
```

PostgreSQL initializes its database on the first run. Only `backend-1` runs Alembic migrations and seeds the admin. The second instance and Celery worker wait for its health check. Readiness should report both PostgreSQL and Redis connected.

### 3. Start the clients

In a second terminal, start the dashboard.

```powershell
cd dashboard
npm ci
npm run dev -- --port 5173 --strictPort
```

In a third terminal, serve the standalone widget from the repository root.

```powershell
python -m http.server 3000 --bind 127.0.0.1 --directory widget
```

### 4. Send the first message

1. Sign in at [the dashboard](http://localhost:5173). Go to **Inboxes → Add inbox**. Use `http://localhost:3000` for the website and allowed origin. Save and select **Script**.
2. Create a local `widget/demo.html` containing the following example. Replace the sample script with the generated snippet for your inbox.
3. Open [the local example](http://localhost:3000/demo.html), start a chat and send a message. In **Conversations → All**, refresh the list, select the conversation and reply.
4. Resolve the chat. The visitor should see a closed notice. **New conversation** should start an empty chat with a new conversation ID.

```html
<!doctype html>
<title>Visitor chat test</title>
<h1>Customer support</h1>
<script src="http://localhost:3000/widget.js"
        data-widget-key="REPLACE_WITH_PUBLIC_WIDGET_KEY"
        data-api-url="http://localhost:8080" async></script>
```

The allowed origin must match the **embedding page**, including scheme and port. For example, `127.0.0.1` and `localhost` are different hosts. Use HTTP rather than opening a local file. If a generated snippet points to port 8080 for the script itself, set `WIDGET_HOST=http://localhost:3000` and recreate the backend containers.

## Environment reference

Compose reads the root [environment template](.env.example) after you copy it to `.env`. The [dashboard template](dashboard/.env.example) contains optional Vite overrides.

| Variable | Local value or purpose |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Initial database account, password and database. The example uses `chat_admin` and `live_chat_db`. |
| `DATABASE_URL` | `postgresql+asyncpg://chat_admin:<password>@postgres:5432/live_chat_db`. Match the PostgreSQL values and URL-encode special characters. |
| `REDIS_URL` | `redis://redis:6379/` for Pub/Sub, presence, assignment state and Celery. |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM` | Private signing secret shared by both instances and signing algorithm, normally `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Staff token lifetime. The example sets 60 minutes. |
| `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Required first-admin seed values described above. |
| `WIDGET_HOST`, `API_HOST` | Public origins for generated scripts. Use `http://localhost:3000` and `http://localhost:8080` without trailing slashes. |
| `VITE_API_BASE_URL` | Optional dashboard API URL, normally `http://localhost:8080/api/v1`. Development defaults to the root `API_HOST`. |
| `API_PROXY_TARGET` | Optional Vite proxy upstream. Use `http://localhost:8080` with `VITE_API_BASE_URL=/api/v1`. |

Backend settings also default to 24 hours for `VISITOR_TOKEN_EXPIRE_HOURS` and the two loopback origins on port 5173 for `DASHBOARD_ORIGINS`. Compose does not currently forward overrides for these two settings. Never put secrets in Vite variables or embed code.

## Tests and diagnostics

```powershell
# Expect two distinct instance names over several requests.
1..6 | ForEach-Object { (Invoke-RestMethod http://localhost:8080/api/health/live).instance }
docker compose exec backend-1 alembic current
docker compose exec redis redis-cli PING
docker compose exec redis redis-cli PUBSUB NUMPAT
docker compose logs --tail 30 backend-1 backend-2 celery-worker celery-beat
npm --prefix dashboard run build
node --check widget/widget.js
docker compose exec backend-1 python -m pytest -q tests
```

The current checkout contains no collected pytest cases and no npm test script. Pytest exit code 5 means no tests were collected. The build and syntax checks do not exercise messaging. Use the [HTTP smoke test](docs/api.md#visitor-smoke-test) and [two-instance delivery test](docs/websockets.md#two-instance-delivery-test) for runtime checks.

To stop the stack, press Ctrl+C in the two frontend terminals and run `docker compose down`. The named PostgreSQL and Redis volumes survive this command. Avoid `down -v` unless you intend to erase local data.
