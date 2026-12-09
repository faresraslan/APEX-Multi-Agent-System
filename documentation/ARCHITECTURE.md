# APEX — Architecture (Foundation Stage)

This document describes the architecture delivered in **Implementation Task 01**
and the extension points reserved for later tasks. It records what exists;
it does not introduce new architectural decisions.

## 1. Approved stack

FastAPI (Python) backend · React + TypeScript frontend · PostgreSQL · Redis ·
Docker · Git. LangGraph orchestration and multi-provider LLM support
(OpenAI, Anthropic, Google Gemini) are approved but **not yet implemented**.

## 2. Monorepo layout

| Path | Responsibility |
|---|---|
| `backend/` | FastAPI service, data access, migrations, backend tests |
| `frontend/` | React dashboard (Vite), frontend tests |
| `docker/` | Development Dockerfiles and entrypoint |
| `documentation/` | Architecture and supporting docs |
| `docker-compose.yml` | Local development topology |

Backend and frontend share no code. Their only contract is the HTTP API;
the TypeScript types in `frontend/src/types/health.ts` mirror the Pydantic
schemas in `backend/app/schemas/`.

## 3. Backend

### 3.1 Layers and dependency direction

```
api (routers, deps)  ──►  services  ──►  database / cache  ──►  core (config, logging)
        │                    │
        └──────► schemas ◄───┘
```

Rules:

- `core` imports nothing from other app packages (except the version constant).
- `database` and `cache` are independent of each other and of `api`.
- `services` contain logic and receive infrastructure objects as arguments.
- `api` is the only layer that knows about HTTP (status codes, `Request`).
- `agents`, `tools`, `providers` must never import from `api`.

There are no circular imports; `app.main` is the composition root.

### 3.2 Application factory and lifecycle

`app/main.py::create_app(settings)` builds the app:

1. Configures logging (`core/logging.py`).
2. Registers a **lifespan** that creates one `Database` (SQLAlchemy engine +
   session factory) and one `RedisClient`, stores them on `app.state`, and
   disposes/closes them on shutdown.
3. Adds CORS (`CORS_ORIGINS`), exception handlers, and the API router at
   `API_V1_PREFIX` (`/api/v1`).

Neither client opens a connection at startup, so the API starts even when
PostgreSQL/Redis are down and can report that real state.

### 3.3 Configuration

`core/config.py::Settings` (Pydantic Settings) is the single source of
configuration. It reads environment variables and `.env` (backend dir or repo
root). Secrets (`POSTGRES_PASSWORD`, `REDIS_URL`) are `SecretStr`. The
SQLAlchemy URL is assembled with `URL.create` (safe escaping, masked in
`str()`). `get_settings()` is cached and injectable via FastAPI `Depends`,
so tests override it with `app.dependency_overrides`.

### 3.4 Dependency injection

`api/deps.py` exposes `DatabaseDep`, `RedisDep`, `DbSessionDep`, and
`SettingsDep`. Routes depend on these, never on globals. `get_db_session`
yields a per-request session that rolls back on error and always closes.

### 3.5 Database foundation

- `database/base.py`: `Base(DeclarativeBase)` with a deterministic constraint
  naming convention for stable Alembic autogenerate output.
- `database/session.py`: `Database` with `pool_pre_ping`, pool sizing, and a
  connect timeout.
- `models/__init__.py`: import point for future models so
  `Base.metadata` is complete for Alembic.
- `alembic/env.py`: URL from `Settings` (never stored in `alembic.ini`);
  supports online/offline modes.
- `alembic/versions/20261209_0001_baseline.py`: empty baseline revision.
  **No business tables exist yet.**

Adding a model later: create `app/models/<name>.py` subclassing `Base`,
import it in `app/models/__init__.py`, then
`alembic revision --autogenerate -m "..."`.

### 3.6 Redis foundation

`cache/redis_client.py::RedisClient` wraps a pooled `redis.Redis` client with
connect/socket timeouts and an explicit `close()`. It is separate from the
PostgreSQL layer. No task queue is implemented.

### 3.7 Health and system endpoints

`services/health_service.py` performs live checks and converts any exception
into an `unavailable` result with a generic message (exception class name
only). Routers map `unavailable` to HTTP 503 while still returning the
structured body. Endpoints are synchronous (`def`) because the drivers are
blocking; FastAPI runs them in its thread pool.

### 3.8 Error handling

`core/exceptions.py` defines `APEXError` (and `NotFoundError`,
`ServiceUnavailableError`) and registers handlers so every error uses the
envelope `{"error": {"code", "message", "details"}}`. Unhandled exceptions
are logged and returned as a generic 500.

## 4. Frontend

```
main.tsx → App.tsx (createBrowserRouter) → routes.tsx
             └─ layouts/DashboardLayout (Sidebar + Header + <Outlet/>)
                  ├─ pages/OverviewPage  → features/system-status/*
                  ├─ pages/PlaceholderPage (Projects, Agents, Tasks, Approvals, Tools, Settings)
                  └─ pages/NotFoundPage
```

| Folder | Responsibility |
|---|---|
| `services/apiClient.ts` | The only Axios instance; `toApiError` normalizes failures (network → "Backend unreachable"). |
| `services/healthService.ts` | Typed calls to health/system endpoints; treats HTTP 503 on dependency checks as a valid "unavailable" response. |
| `hooks/useAsyncResource.ts` | Loading / success / error state, refresh, optional polling, stale-response protection. |
| `features/system-status/` | `serviceView.ts` maps real responses to display state; `ServiceStatusCard`; `SystemStatusPanel` (polls every 30 s, manual refresh). |
| `components/ui/` | Design-system primitives: Button, Card, Icon, PageHeader, Spinner, StatusBadge. |
| `components/layout/` | Sidebar, Header, and `navigation.ts` (single source of nav items and routes). |
| `types/` | Centralized TypeScript contracts. |

Status display rules: statuses come only from real responses. Backend down
→ "Unreachable"; dependency 503 → "Unavailable" with the backend's message;
dependency check impossible because the backend is down → "Unknown". Placeholder
modules show "Not implemented" and display no counts or fake activity.

Design tokens are Tailwind v4 `@theme` variables in `src/index.css` (dark navy
sidebar, light surface, blue/cyan accents).

In development the browser calls `/api/v1` on the Vite server, which proxies
to `VITE_PROXY_TARGET` (`http://localhost:8000` locally, `http://backend:8000`
in Compose). CORS is also configured on the backend for direct access.

## 5. Docker development topology

| Service | Image | Health check | Depends on |
|---|---|---|---|
| `postgres` | `postgres:18-alpine` | `pg_isready` | — |
| `redis` | `redis:8-alpine` (AOF) | `redis-cli ping` | — |
| `backend` | `docker/backend/Dockerfile` (Python 3.12, user `apex`) | GET `/api/v1/health` | postgres, redis (healthy) |
| `frontend` | `docker/frontend/Dockerfile` (Node 22, user `node`) | GET `/` | backend (healthy) |

Named volumes `postgres_data` and `redis_data` persist data. Host ports are
bound to `127.0.0.1`. All services use `no-new-privileges`. Source is
bind-mounted for hot reload. This setup is for development only.

## 6. Reserved extension points (not implemented)

| Package | Future contents | Constraints |
|---|---|---|
| `app/agents/` | `BaseAgent` contract with typed I/O schemas; `AgentRegistry`; concrete agents; LangGraph workflows consume agents through the registry. | No HTTP imports. LLM access only via `providers`, tool access only via `tools`. |
| `app/tools/` | `BaseTool` contract with declared risk level; `ToolRegistry`. | Sensitive tools must pass a **backend-enforced** human-approval check before execution. |
| `app/providers/` | Provider-agnostic LLM interface; OpenAI, Anthropic, Gemini adapters; provider registry. | API keys via `Settings` as `SecretStr`, never logged or returned. |

New agents, tools, and providers should register through their registry
without changes to core modules. Abstractions will be added in the task that
first needs them.

## 7. Human Approval Mode (future)

Approval of destructive operations, deployments, secret access, and
security-relevant network operations will be enforced in the backend
(persisted approval records checked by the tool-execution layer), not by
prompts. This foundation reserves the boundaries only; no approval logic
exists yet.
