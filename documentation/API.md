# APEX API Reference — Projects & Requirements

All paths are under `/api/v1`. Interactive OpenAPI docs:
`http://localhost:8000/api/v1/docs`.

The examples below were captured from a running backend (Task 02, Batch 2).

## Conventions

- Request and response bodies are JSON. Unknown request fields are rejected (422).
- Ids are UUIDs. A malformed UUID returns **422**; a well-formed id that does
  not exist returns **404**.
- Timestamps are ISO-8601 in UTC.
- Every error uses the shared envelope:

```json
{"error": {"code": "machine_readable_code", "message": "Human-readable text.", "details": null}}
```

| Status | `error.code` | When |
|---|---|---|
| 404 | `project_not_found` | Project id does not exist |
| 404 | `requirement_not_found` | Requirement does not exist **or belongs to another project** |
| 409 | `project_archived` | Modifying an archived project or its requirements |
| 409 | `project_already_archived` | Archiving an archived project |
| 409 | `project_not_archived` | Restoring or deleting a project that is not archived |
| 409 | `project_has_requirements` | Deleting an archived project that still has requirements |
| 409 | `integrity_conflict` | A database constraint rejected the change (no internal details exposed) |
| 422 | `validation_error` | Invalid body, query parameter, UUID, enum value, or pagination value |
| 503 | `database_unavailable` | PostgreSQL is unreachable |

### Enumerations

- `project_type`: `WEB_APPLICATION`, `DESKTOP_APPLICATION`, `MOBILE_APPLICATION`,
  `API_BACKEND`, `AI_MACHINE_LEARNING`, `DATA_ENGINEERING`, `AUTOMATION`,
  `PYTHON_APPLICATION`, `OTHER`
- `status`: `DRAFT`, `PLANNING`, `IN_PROGRESS`, `PAUSED`, `COMPLETED`, `ARCHIVED`
  (`ARCHIVED` is set only through the archive endpoint)
- `priority`: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`

### Business rules

- Archived projects are read-only: `PATCH` and all requirement writes return 409
  until the project is restored. Reading is always allowed.
- Archiving stores the previous status in `status_before_archive`; restoring
  returns the project to that status.
- `DELETE` is allowed only for an **archived** project with **zero** requirements.
- Requirements are always addressed through their own project; another
  project's id in the URL returns 404.

## Projects

| Method & path | Success | Errors |
|---|---|---|
| `POST /projects` | 201 `ProjectRead` | 422 |
| `GET /projects` | 200 `Page[ProjectRead]` | 422 |
| `GET /projects/stats` | 200 `ProjectStats` | — |
| `GET /projects/{project_id}` | 200 `ProjectRead` | 404, 422 |
| `PATCH /projects/{project_id}` | 200 `ProjectRead` | 404, 409, 422 |
| `POST /projects/{project_id}/archive` | 200 `ProjectRead` | 404, 409 |
| `POST /projects/{project_id}/restore` | 200 `ProjectRead` | 404, 409 |
| `DELETE /projects/{project_id}` | 204 (empty body) | 404, 409 |

### Create a project

```http
POST /api/v1/projects
Content-Type: application/json

{
  "name": "Customer Portal",
  "description": "Self-service portal for customers.",
  "project_type": "WEB_APPLICATION",
  "status": "PLANNING"
}
```

`name` (1–120 chars, trimmed) and `project_type` are required. `description`
is optional (max 5000; blank becomes `null`). `status` defaults to `DRAFT`.

Response `201 Created`:

```json
{
  "id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597",
  "name": "Customer Portal",
  "description": "Self-service portal for customers.",
  "project_type": "WEB_APPLICATION",
  "status": "PLANNING",
  "status_before_archive": null,
  "owner_id": null,
  "requirement_count": 0,
  "created_at": "2026-12-09T20:10:55.268054Z",
  "updated_at": "2026-12-09T20:10:55.268054Z",
  "archived_at": null
}
```

### List projects

```http
GET /api/v1/projects?page=1&page_size=20&search=portal&status=PLANNING
```

| Query parameter | Default | Rules |
|---|---|---|
| `page` | 1 | integer ≥ 1 |
| `page_size` | 20 | integer 1–100 |
| `search` | — | case-insensitive substring of the name (max 120); `%` and `_` match literally |
| `status` | — | repeatable, e.g. `status=PLANNING&status=PAUSED` |
| `project_type` | — | repeatable |
| `include_archived` | `false` | archived projects are hidden unless this is `true` or `status=ARCHIVED` is requested |

Results are ordered by `updated_at` descending. A page past the end returns
`items: []` with the real `total`.

Response `200 OK`:

```json
{
  "items": [
    {
      "id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597",
      "name": "Customer Portal",
      "description": "Self-service portal for customers.",
      "project_type": "WEB_APPLICATION",
      "status": "PLANNING",
      "status_before_archive": null,
      "owner_id": null,
      "requirement_count": 1,
      "created_at": "2026-12-09T20:10:55.268054Z",
      "updated_at": "2026-12-09T20:10:55.268054Z",
      "archived_at": null
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

Invalid pagination (`GET /api/v1/projects?page_size=500`) → `422`:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": [
      {
        "type": "less_than_equal",
        "loc": ["query", "page_size"],
        "msg": "Input should be less than or equal to 100",
        "input": "500",
        "ctx": {"le": 100}
      }
    ]
  }
}
```

### Project counters

```http
GET /api/v1/projects/stats
```

`active` = DRAFT + PLANNING + IN_PROGRESS + PAUSED.

```json
{
  "total": 1,
  "active": 1,
  "completed": 0,
  "archived": 0,
  "by_status": {"DRAFT": 0, "PLANNING": 1, "IN_PROGRESS": 0, "PAUSED": 0, "COMPLETED": 0, "ARCHIVED": 0}
}
```

### Get a project

```http
GET /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597
```

Returns `200` with a `ProjectRead` body. Missing id → `404`:

```json
{
  "error": {
    "code": "project_not_found",
    "message": "Project not found.",
    "details": {"project_id": "00000000-0000-4000-8000-000000000000"}
  }
}
```

### Update a project

```http
PATCH /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597
Content-Type: application/json

{"status": "IN_PROGRESS"}
```

Only fields present in the body change. At least one field is required.
`name`, `project_type` and `status` cannot be `null`; `description` can be
`null` to clear it. `status: "ARCHIVED"` is rejected (use the archive endpoint).

Response `200 OK` (excerpt):

```json
{
  "id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597",
  "status": "IN_PROGRESS",
  "updated_at": "2026-12-09T20:10:55.374935Z"
}
```

On an archived project → `409`:

```json
{
  "error": {
    "code": "project_archived",
    "message": "Archived projects are read-only. Restore the project first.",
    "details": {"project_id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597"}
  }
}
```

### Archive a project

```http
POST /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/archive
```

Response `200 OK` (excerpt):

```json
{
  "status": "ARCHIVED",
  "status_before_archive": "IN_PROGRESS",
  "archived_at": "2026-12-09T20:10:55.403405Z"
}
```

### Restore a project

```http
POST /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/restore
```

Response `200 OK` (excerpt):

```json
{
  "status": "IN_PROGRESS",
  "status_before_archive": null,
  "archived_at": null
}
```

### Delete a project

```http
DELETE /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597
```

`204 No Content` when the project is archived and has no requirements.
Otherwise `409`, for example:

```json
{
  "error": {
    "code": "project_has_requirements",
    "message": "Projects that still have requirements cannot be deleted. Delete the requirements first.",
    "details": {"project_id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597", "requirement_count": 1}
  }
}
```

## Requirements

Base path: `/api/v1/projects/{project_id}/requirements`

| Method & path | Success | Errors |
|---|---|---|
| `POST /` | 201 `RequirementRead` | 404, 409, 422 |
| `GET /` | 200 `RequirementList` | 404, 422 |
| `GET /{requirement_id}` | 200 `RequirementRead` | 404, 422 |
| `PATCH /{requirement_id}` | 200 `RequirementRead` | 404, 409, 422 |
| `DELETE /{requirement_id}` | 204 (empty body) | 404, 409 |

### Create a requirement

```http
POST /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/requirements
Content-Type: application/json

{
  "title": "User login",
  "description": "Users sign in with email and password.",
  "priority": "HIGH"
}
```

`title` (1–200) and `description` (1–10000) are required and trimmed.
`priority` defaults to `MEDIUM`.

Response `201 Created`:

```json
{
  "id": "8fa08e5d-9135-4d28-a780-43ba954de810",
  "project_id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597",
  "title": "User login",
  "description": "Users sign in with email and password.",
  "priority": "HIGH",
  "created_at": "2026-12-09T20:10:55.312299Z",
  "updated_at": "2026-12-09T20:10:55.312299Z"
}
```

### List requirements

```http
GET /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/requirements
```

Ordered by priority (CRITICAL → HIGH → MEDIUM → LOW), then by creation time.
Archived projects can still be listed.

```json
{
  "items": [
    {
      "id": "8fa08e5d-9135-4d28-a780-43ba954de810",
      "project_id": "cbbd0bea-ca4c-43c9-b376-0c40a4191597",
      "title": "User login",
      "description": "Users sign in with email and password.",
      "priority": "HIGH",
      "created_at": "2026-12-09T20:10:55.312299Z",
      "updated_at": "2026-12-09T20:10:55.312299Z"
    }
  ],
  "total": 1
}
```

### Update a requirement

```http
PATCH /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/requirements/8fa08e5d-9135-4d28-a780-43ba954de810
Content-Type: application/json

{"priority": "CRITICAL"}
```

At least one field; provided fields cannot be `null`. Returns `200` with the
updated `RequirementRead`.

### Delete a requirement

```http
DELETE /api/v1/projects/cbbd0bea-ca4c-43c9-b376-0c40a4191597/requirements/8fa08e5d-9135-4d28-a780-43ba954de810
```

Returns `204 No Content`.

### Cross-project access

Requesting a requirement through a different project's URL returns `404`,
exactly as if it did not exist:

```http
GET /api/v1/projects/63e93f83-4824-405e-a779-538e46690c3c/requirements/8fa08e5d-9135-4d28-a780-43ba954de810
```

```json
{
  "error": {
    "code": "requirement_not_found",
    "message": "Requirement not found.",
    "details": {
      "project_id": "63e93f83-4824-405e-a779-538e46690c3c",
      "requirement_id": "8fa08e5d-9135-4d28-a780-43ba954de810"
    }
  }
}
```
