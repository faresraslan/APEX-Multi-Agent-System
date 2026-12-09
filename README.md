# APEX — Multi-Agent AI Software Development System

APEX is a general-purpose AI software development platform. It will use
specialized AI agents to turn natural-language requirements into complete
software projects: web, desktop, and mobile apps, APIs and backends, AI/ML,
data engineering, and automation.

> **Current stage: Implementation Task 01 (Foundation).**
> This repository contains the project foundation only: the FastAPI backend,
> PostgreSQL/Redis integration, Alembic migrations, the React dashboard shell,
> real health monitoring, Docker-based development, and tests.
> **Agents, LangGraph orchestration, LLM providers, tools, and the business
> modules (projects, tasks, approvals) are not implemented yet.**

---

## Architecture overview

```
 Browser ──► React dashboard (Vite :5173)
                │  /api/* (Vite dev proxy)
                ▼
          FastAPI backend (:8000)  ── /api/v1
           ├─ api/        routers + dependencies
           ├─ services/   health checks (live SELECT 1 / PING)
           ├─ database/   SQLAlchemy engine + sessions ──► PostgreSQL 18
           ├─ cache/      Redis client                ──► Redis 8
           └─ agents/ tools/ providers/   (reserved extension points)
```

See [`documentation/ARCHITECTURE.md`](documentation/ARCHITECTURE.md) for layering
rules, lifecycles, and extension points.

## Technology stack

| Area | Technology | Version (pinned) |
|---|---|---|
| Backend runtime | Python | 3.12 (`python:3.12-slim`) |
| Web framework | FastAPI / Starlette | 0.166.0 / 1.10.0 |
| ASGI server | Uvicorn (`[standard]`) | 0.56.0 |
| Validation / config | Pydantic / Pydantic Settings | 2.14.4 / 2.16.4 |
| ORM | SQLAlchemy | 2.1.10 |
| Migrations | Alembic | 1.20.1 |
| PostgreSQL driver | psycopg (binary) | 3.3.10 |
| Redis client | redis-py | 8.2.0 |
| Backend tests | pytest / httpx2 | 9.2.0 / 2.18.1 |
| Frontend runtime | Node.js | 22 LTS (`node:22-alpine`) |
| UI | React / React DOM | 19.3.1 |
| Language | TypeScript | 5.9.3 |
| Build tool | Vite / @vitejs/plugin-react | 7.3.8 / 5.2.0 |
| Styling | Tailwind CSS (+ @tailwindcss/vite) | 4.3.5 |
| Routing | React Router | 7.18.7 |
| HTTP client | Axios | 1.22.0 |
| Frontend tests | Vitest / Testing Library / jsdom | 4.1.12 / 16.3.3 / 27.4.0 |
| Database | PostgreSQL | 18 (`postgres:18-alpine`) |
| Cache | Redis | 8 (`redis:8-alpine`) |

Exact versions live in `backend/requirements*.txt` and `frontend/package.json`
(+ `package-lock.json`).

## Directory structure

```
APEX/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app factory + lifespan
│   │   ├── api/               # routers (api/v1/endpoints) and dependencies
│   │   ├── core/              # config, logging, exception handling
│   │   ├── database/          # SQLAlchemy Base, engine & session lifecycle
│   │   ├── cache/             # Redis client lifecycle
│   │   ├── models/            # ORM models (none yet)
│   │   ├── schemas/           # Pydantic API contracts
│   │   ├── services/          # health-check service
│   │   ├── agents/            # reserved: BaseAgent / AgentRegistry
│   │   ├── tools/             # reserved: BaseTool / ToolRegistry
│   │   └── providers/         # reserved: multi-provider LLM abstraction
│   ├── alembic/               # migration environment + versions/
│   ├── tests/
│   ├── alembic.ini
│   ├── pyproject.toml         # pytest config
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── components/{layout,ui}/
│   │   ├── layouts/  pages/  features/system-status/
│   │   ├── services/          # centralized Axios client + health service
│   │   ├── hooks/  types/  assets/  test/
│   │   ├── routes.tsx  App.tsx  main.tsx  index.css
│   ├── package.json  vite.config.ts  tsconfig*.json
├── docker/
│   ├── backend/{Dockerfile,entrypoint.sh}
│   └── frontend/Dockerfile
├── documentation/ARCHITECTURE.md
├── .env.example  .gitignore  .dockerignore
├── docker-compose.yml
└── README.md
```

## Prerequisites

- **Docker path:** Docker Engine 24+ with Docker Compose v2.
- **Local path:** Python 3.12, Node.js 22.12+ (npm 10+), PostgreSQL 16+ and Redis 7+.

## Environment setup

```bash
cp .env.example .env
# Edit .env: at minimum replace POSTGRES_PASSWORD=change_me
```

`.env` is git-ignored. `.env.example` contains placeholders only. Inside Docker
Compose, `POSTGRES_HOST` and `REDIS_URL` are overridden to the container
service names automatically.

## Running with Docker (recommended)

```bash
docker compose up --build -d        # build images and start all services
docker compose ps                   # status + health of each service
docker compose logs -f backend      # follow logs (backend|frontend|postgres|redis)
docker compose stop                 # stop containers (keep them)
docker compose down                 # remove containers (data volumes are kept)
```

| Service | URL (host) | Notes |
|---|---|---|
| Dashboard | http://localhost:5173 | Vite dev server with HMR |
| API | http://localhost:8000/api/v1 | Uvicorn with `--reload` |
| API docs | http://localhost:8000/api/v1/docs | OpenAPI / Swagger UI |
| PostgreSQL | 127.0.0.1:5432 | persistent volume `apex_postgres_data` |
| Redis | 127.0.0.1:6379 | volume `apex_redis_data` (AOF) |

All ports are bound to `127.0.0.1` only. The backend applies
`alembic upgrade head` on start (`RUN_MIGRATIONS=true`, development only).

> **Warning:** `docker compose down -v` **deletes** the database volume. Only run it if
> you intend to wipe local data.

## Local development (without Docker)

Start PostgreSQL and Redis yourself (or only those two via
`docker compose up -d postgres redis`), then:

```bash
# Backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm ci
npm run dev            # http://localhost:5173, proxies /api -> :8000
```

The backend reads `.env` from `backend/` or the repository root.

## Testing

```bash
# Backend (from backend/, with POSTGRES_* and REDIS_URL pointing at live services)
pytest -v

# Frontend (from frontend/)
npm test               # vitest run
npm run typecheck      # tsc
npm run build          # type-check + production build

# Inside Docker
docker compose exec backend pytest -v
docker compose exec frontend npm test
```

Backend tests marked `integration` need reachable PostgreSQL/Redis; if they are
unreachable those tests are **skipped with an explicit reason**, never silently
passed. "Unavailable" scenarios use real connection attempts to a closed port.

## Health endpoints

All endpoints are under `/api/v1`.

| Method & path | Success | Failure | Body |
|---|---|---|---|
| `GET /health` | 200 | — (no response = down) | `{"status":"ok","service":"api","timestamp":...}` |
| `GET /health/database` | 200 | **503** | `ServiceHealthResponse` |
| `GET /health/redis` | 200 | **503** | `ServiceHealthResponse` |
| `GET /system/info` | 200 | — | name, full_name, version, environment, api_version, stage |

`ServiceHealthResponse`:

```json
{
  "service": "database",
  "status": "ok | unavailable",
  "latency_ms": 1.23,
  "detail": null,
  "timestamp": "2026-12-09T15:33:38.635Z"
}
```

- Checks are live (`SELECT 1` for PostgreSQL, `PING` for Redis) with short timeouts.
- On failure, `detail` is a generic message such as
  `"Database connection failed (OperationalError)."`; full errors are logged
  server-side only.
- No endpoint returns hosts, credentials, connection strings, or keys.

## Security notes

- No secrets in source control; configuration via environment only.
- Passwords are held as `SecretStr` and masked in `repr`/logs.
- Containers run as non-root users with `no-new-privileges`; no privileged mode.
- Error responses use a uniform envelope and never include stack traces.
- Redis has no password in the development setup (bound to localhost only).
