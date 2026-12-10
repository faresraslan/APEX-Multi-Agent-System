"""Project requirement API tests (real PostgreSQL, rolled back after every test)."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text

pytestmark = pytest.mark.integration

PROJECTS = "/api/v1/projects"
MISSING_ID = "00000000-0000-4000-8000-000000000000"


def _project(client: TestClient, name: str = "Portal") -> str:
    response = client.post(PROJECTS, json={"name": name, "project_type": "WEB_APPLICATION"})
    assert response.status_code == 201, response.text
    return response.json()["id"]  # type: ignore[no-any-return]


def _requirements_url(project_id: str) -> str:
    return f"{PROJECTS}/{project_id}/requirements"


def _requirement(client: TestClient, project_id: str, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"title": "Login", "description": "Users can sign in."}
    payload.update(overrides)
    response = client.post(_requirements_url(project_id), json=payload)
    assert response.status_code == 201, response.text
    return response.json()  # type: ignore[no-any-return]


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]  # type: ignore[no-any-return]


# ------------------------------------------------------------------- create


def test_create_requirement(api_client: TestClient) -> None:
    project_id = _project(api_client)
    body = _requirement(api_client, project_id, title="  Login  ", priority="HIGH")
    assert body["project_id"] == project_id
    assert body["title"] == "Login"
    assert body["priority"] == "HIGH"
    assert body["created_at"] and body["updated_at"]
    assert api_client.get(f"{PROJECTS}/{project_id}").json()["requirement_count"] == 1


def test_create_requirement_defaults_to_medium(api_client: TestClient) -> None:
    project_id = _project(api_client)
    assert _requirement(api_client, project_id)["priority"] == "MEDIUM"


@pytest.mark.parametrize(
    "payload",
    [
        {"description": "No title"},
        {"title": "No description"},
        {"title": " ", "description": "Blank title"},
        {"title": "Blank description", "description": "   "},
        {"title": "x" * 201, "description": "Too long"},
        {"title": "T", "description": "x" * 10001},
        {"title": "T", "description": "D", "priority": "URGENT"},
        {"title": "T", "description": "D", "project_id": MISSING_ID},
    ],
)
def test_create_requirement_rejects_invalid_input(
    api_client: TestClient, payload: dict[str, Any]
) -> None:
    project_id = _project(api_client)
    response = api_client.post(_requirements_url(project_id), json=payload)
    assert response.status_code == 422
    assert _error_code(response) == "validation_error"


def test_create_requirement_for_missing_project_returns_404(api_client: TestClient) -> None:
    response = api_client.post(
        _requirements_url(MISSING_ID), json={"title": "T", "description": "D"}
    )
    assert response.status_code == 404
    assert _error_code(response) == "project_not_found"


def test_create_requirement_on_archived_project_returns_409(api_client: TestClient) -> None:
    project_id = _project(api_client)
    api_client.post(f"{PROJECTS}/{project_id}/archive")
    response = api_client.post(
        _requirements_url(project_id), json={"title": "T", "description": "D"}
    )
    assert response.status_code == 409
    assert _error_code(response) == "project_archived"


# --------------------------------------------------------------------- list


def test_list_requirements_ordered_by_priority_then_creation(
    api_client: TestClient, db_connection: Connection
) -> None:
    project_id = _project(api_client)
    created = [
        _requirement(api_client, project_id, title=title, priority=priority)
        for title, priority in [
            ("low", "LOW"),
            ("medium-1", "MEDIUM"),
            ("critical", "CRITICAL"),
            ("medium-2", "MEDIUM"),
            ("high", "HIGH"),
        ]
    ]
    # All test requests share one transaction, so now() is identical for every
    # row; give each row a distinct creation time to verify the tie-breaker.
    for offset, requirement in enumerate(created):
        db_connection.execute(
            text(
                "UPDATE project_requirements SET created_at = "
                "TIMESTAMPTZ '2026-01-01 00:00:00+00' + make_interval(mins => :offset) "
                "WHERE id = :id"
            ),
            {"offset": offset, "id": requirement["id"]},
        )
    body = api_client.get(_requirements_url(project_id)).json()
    assert body["total"] == 5
    assert [item["title"] for item in body["items"]] == [
        "critical",
        "high",
        "medium-1",
        "medium-2",
        "low",
    ]


def test_list_requirements_empty(api_client: TestClient) -> None:
    project_id = _project(api_client)
    assert api_client.get(_requirements_url(project_id)).json() == {"items": [], "total": 0}


def test_list_requirements_only_returns_own_project(api_client: TestClient) -> None:
    first, second = _project(api_client, "First"), _project(api_client, "Second")
    _requirement(api_client, first, title="mine")
    _requirement(api_client, second, title="theirs")
    titles = [item["title"] for item in api_client.get(_requirements_url(first)).json()["items"]]
    assert titles == ["mine"]


def test_list_requirements_of_archived_project_is_allowed(api_client: TestClient) -> None:
    project_id = _project(api_client)
    _requirement(api_client, project_id)
    api_client.post(f"{PROJECTS}/{project_id}/archive")
    response = api_client.get(_requirements_url(project_id))
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_list_requirements_for_missing_project_returns_404(api_client: TestClient) -> None:
    assert api_client.get(_requirements_url(MISSING_ID)).status_code == 404


# ------------------------------------------------------------------ details


def test_get_requirement(api_client: TestClient) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id)
    response = api_client.get(f"{_requirements_url(project_id)}/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_requirement_returns_404(api_client: TestClient) -> None:
    project_id = _project(api_client)
    response = api_client.get(f"{_requirements_url(project_id)}/{MISSING_ID}")
    assert response.status_code == 404
    assert _error_code(response) == "requirement_not_found"


def test_malformed_requirement_id_returns_422(api_client: TestClient) -> None:
    project_id = _project(api_client)
    response = api_client.get(f"{_requirements_url(project_id)}/not-a-uuid")
    assert response.status_code == 422


# ------------------------------------------------------------------- update


def test_update_requirement_partial(api_client: TestClient) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id, priority="LOW")
    response = api_client.patch(
        f"{_requirements_url(project_id)}/{created['id']}", json={"priority": "CRITICAL"}
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["priority"], body["title"], body["description"]) == (
        "CRITICAL",
        created["title"],
        created["description"],
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": None},
        {"description": None},
        {"priority": None},
        {"title": ""},
        {"priority": "URGENT"},
        {"project_id": MISSING_ID},
    ],
)
def test_update_requirement_rejects_invalid_input(
    api_client: TestClient, payload: dict[str, Any]
) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id)
    response = api_client.patch(f"{_requirements_url(project_id)}/{created['id']}", json=payload)
    assert response.status_code == 422


def test_update_requirement_on_archived_project_returns_409(api_client: TestClient) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id)
    api_client.post(f"{PROJECTS}/{project_id}/archive")
    response = api_client.patch(
        f"{_requirements_url(project_id)}/{created['id']}", json={"title": "New"}
    )
    assert response.status_code == 409
    assert _error_code(response) == "project_archived"


def test_update_missing_requirement_returns_404(api_client: TestClient) -> None:
    project_id = _project(api_client)
    response = api_client.patch(
        f"{_requirements_url(project_id)}/{MISSING_ID}", json={"title": "X"}
    )
    assert response.status_code == 404


# ------------------------------------------------------------------- delete


def test_delete_requirement(api_client: TestClient) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id)
    url = f"{_requirements_url(project_id)}/{created['id']}"
    response = api_client.delete(url)
    assert response.status_code == 204
    assert response.content == b""
    assert api_client.get(url).status_code == 404
    assert api_client.get(f"{PROJECTS}/{project_id}").json()["requirement_count"] == 0


def test_delete_requirement_on_archived_project_returns_409(api_client: TestClient) -> None:
    project_id = _project(api_client)
    created = _requirement(api_client, project_id)
    api_client.post(f"{PROJECTS}/{project_id}/archive")
    response = api_client.delete(f"{_requirements_url(project_id)}/{created['id']}")
    assert response.status_code == 409


def test_delete_missing_requirement_returns_404(api_client: TestClient) -> None:
    project_id = _project(api_client)
    assert api_client.delete(f"{_requirements_url(project_id)}/{MISSING_ID}").status_code == 404


# ------------------------------------------------------- cross-project access


def test_cross_project_requirement_access_returns_404(api_client: TestClient) -> None:
    owner, other = _project(api_client, "Owner"), _project(api_client, "Other")
    requirement = _requirement(api_client, owner)
    foreign_url = f"{_requirements_url(other)}/{requirement['id']}"

    for response in (
        api_client.get(foreign_url),
        api_client.patch(foreign_url, json={"title": "Hijacked"}),
        api_client.delete(foreign_url),
    ):
        assert response.status_code == 404
        assert _error_code(response) == "requirement_not_found"

    own = api_client.get(f"{_requirements_url(owner)}/{requirement['id']}").json()
    assert own["title"] == requirement["title"]


def test_requirement_under_missing_project_returns_404(api_client: TestClient) -> None:
    owner = _project(api_client)
    requirement = _requirement(api_client, owner)
    response = api_client.get(f"{_requirements_url(MISSING_ID)}/{requirement['id']}")
    assert response.status_code == 404
    assert _error_code(response) == "project_not_found"
