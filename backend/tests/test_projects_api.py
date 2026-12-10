"""Project API tests (real PostgreSQL, rolled back after every test)."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, text

pytestmark = pytest.mark.integration

BASE = "/api/v1/projects"
MISSING_ID = "00000000-0000-4000-8000-000000000000"


def _create(client: TestClient, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"name": "Inventory Service", "project_type": "API_BACKEND"}
    payload.update(overrides)
    response = client.post(BASE, json=payload)
    assert response.status_code == 201, response.text
    return response.json()  # type: ignore[no-any-return]


def _add_requirement(client: TestClient, project_id: str) -> dict[str, Any]:
    response = client.post(
        f"{BASE}/{project_id}/requirements",
        json={"title": "Login", "description": "Users can sign in."},
    )
    assert response.status_code == 201, response.text
    return response.json()  # type: ignore[no-any-return]


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]  # type: ignore[no-any-return]


# ------------------------------------------------------------------- create


def test_create_project_returns_201_with_defaults(api_client: TestClient) -> None:
    body = _create(api_client, name="  Inventory Service  ", description="   ")
    assert uuid.UUID(body["id"])
    assert body["name"] == "Inventory Service"
    assert body["description"] is None
    assert body["project_type"] == "API_BACKEND"
    assert body["status"] == "DRAFT"
    assert body["status_before_archive"] is None
    assert body["archived_at"] is None
    assert body["owner_id"] is None
    assert body["requirement_count"] == 0
    assert body["created_at"] and body["updated_at"]


def test_create_project_with_explicit_status(api_client: TestClient) -> None:
    body = _create(api_client, status="PLANNING", description="Tracks stock.")
    assert body["status"] == "PLANNING"
    assert body["description"] == "Tracks stock."


@pytest.mark.parametrize(
    "payload",
    [
        {"project_type": "API_BACKEND"},
        {"name": "   ", "project_type": "API_BACKEND"},
        {"name": "x" * 121, "project_type": "API_BACKEND"},
        {"name": "Valid"},
        {"name": "Valid", "project_type": "SPACESHIP"},
        {"name": "Valid", "project_type": "WEB_APPLICATION", "status": "DONE"},
        {"name": "Valid", "project_type": "WEB_APPLICATION", "status": "ARCHIVED"},
        {"name": "Valid", "project_type": "WEB_APPLICATION", "description": "x" * 5001},
        {"name": "Valid", "project_type": "WEB_APPLICATION", "owner_id": MISSING_ID},
    ],
)
def test_create_project_rejects_invalid_input(
    api_client: TestClient, payload: dict[str, Any]
) -> None:
    response = api_client.post(BASE, json=payload)
    assert response.status_code == 422
    assert _error_code(response) == "validation_error"


# --------------------------------------------------------------------- list


def test_list_projects_empty(api_client: TestClient) -> None:
    response = api_client.get(BASE)
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 20,
        "total_pages": 0,
    }


def test_list_projects_newest_update_first(
    api_client: TestClient, db_connection: Connection
) -> None:
    ids = {name: _create(api_client, name=name)["id"] for name in ("Old", "Newest", "Middle")}
    # All test requests share one transaction, so now() is identical for every
    # row; set distinct update times explicitly to verify the ordering.
    for name, day in (("Old", 1), ("Newest", 3), ("Middle", 2)):
        db_connection.execute(
            text("UPDATE projects SET updated_at = make_date(2026, 1, :day) WHERE id = :id"),
            {"day": day, "id": ids[name]},
        )
    names = [item["name"] for item in api_client.get(BASE).json()["items"]]
    assert names == ["Newest", "Middle", "Old"]


def test_list_projects_pagination(api_client: TestClient) -> None:
    for index in range(5):
        _create(api_client, name=f"Project {index}")
    page1 = api_client.get(BASE, params={"page": 1, "page_size": 2}).json()
    page3 = api_client.get(BASE, params={"page": 3, "page_size": 2}).json()
    beyond = api_client.get(BASE, params={"page": 4, "page_size": 2}).json()
    assert (page1["total"], page1["total_pages"], len(page1["items"])) == (5, 3, 2)
    assert (page3["page"], len(page3["items"])) == (3, 1)
    assert beyond["items"] == [] and beyond["total"] == 5
    seen = {
        item["id"]
        for number in (1, 2, 3)
        for item in api_client.get(BASE, params={"page": number, "page_size": 2}).json()["items"]
    }
    assert len(seen) == 5


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"page": "abc"},
        {"page_size": 0},
        {"page_size": 101},
        {"status": "DONE"},
        {"project_type": "SPACESHIP"},
        {"search": "x" * 121},
    ],
)
def test_list_projects_rejects_invalid_query(
    api_client: TestClient, params: dict[str, Any]
) -> None:
    response = api_client.get(BASE, params=params)
    assert response.status_code == 422
    assert _error_code(response) == "validation_error"


def test_list_projects_search_is_case_insensitive(api_client: TestClient) -> None:
    _create(api_client, name="Customer Portal")
    _create(api_client, name="Billing Engine")
    items = api_client.get(BASE, params={"search": "  PORTAL "}).json()["items"]
    assert [item["name"] for item in items] == ["Customer Portal"]


def test_list_projects_search_treats_wildcards_literally(api_client: TestClient) -> None:
    _create(api_client, name="Plan 100% done")
    _create(api_client, name="Plan 1000 done")
    _create(api_client, name="snake_case tool")
    _create(api_client, name="snakeXcase tool")
    assert [i["name"] for i in api_client.get(BASE, params={"search": "100%"}).json()["items"]] == [
        "Plan 100% done"
    ]
    assert [i["name"] for i in api_client.get(BASE, params={"search": "e_c"}).json()["items"]] == [
        "snake_case tool"
    ]


def test_list_projects_filter_by_status_and_type(api_client: TestClient) -> None:
    _create(api_client, name="A", status="PLANNING", project_type="WEB_APPLICATION")
    _create(api_client, name="B", status="IN_PROGRESS", project_type="WEB_APPLICATION")
    _create(api_client, name="C", status="PLANNING", project_type="AUTOMATION")

    def names(params: Any) -> set[str]:
        return {item["name"] for item in api_client.get(BASE, params=params).json()["items"]}

    assert names({"status": "PLANNING"}) == {"A", "C"}
    assert names({"status": ["PLANNING", "IN_PROGRESS"]}) == {"A", "B", "C"}
    assert names({"project_type": "WEB_APPLICATION"}) == {"A", "B"}
    assert names({"status": "PLANNING", "project_type": "AUTOMATION"}) == {"C"}


def test_list_projects_excludes_archived_by_default(api_client: TestClient) -> None:
    _create(api_client, name="Live")
    archived = _create(api_client, name="Old")
    api_client.post(f"{BASE}/{archived['id']}/archive")

    def names(params: Any) -> set[str]:
        return {item["name"] for item in api_client.get(BASE, params=params).json()["items"]}

    assert names({}) == {"Live"}
    assert names({"include_archived": "true"}) == {"Live", "Old"}
    assert names({"status": "ARCHIVED"}) == {"Old"}


def test_project_stats(api_client: TestClient) -> None:
    _create(api_client, status="DRAFT")
    _create(api_client, status="IN_PROGRESS")
    _create(api_client, status="COMPLETED")
    archived = _create(api_client, status="PAUSED")
    api_client.post(f"{BASE}/{archived['id']}/archive")
    body = api_client.get(f"{BASE}/stats").json()
    assert (body["total"], body["active"], body["completed"], body["archived"]) == (4, 2, 1, 1)
    assert body["by_status"]["PAUSED"] == 0
    assert body["by_status"]["ARCHIVED"] == 1


# ------------------------------------------------------------------ details


def test_get_project_details(api_client: TestClient) -> None:
    created = _create(api_client)
    _add_requirement(api_client, created["id"])
    response = api_client.get(f"{BASE}/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["requirement_count"] == 1


def test_get_missing_project_returns_404(api_client: TestClient) -> None:
    response = api_client.get(f"{BASE}/{MISSING_ID}")
    assert response.status_code == 404
    assert _error_code(response) == "project_not_found"


def test_malformed_project_id_returns_422(api_client: TestClient) -> None:
    response = api_client.get(f"{BASE}/not-a-uuid")
    assert response.status_code == 422
    assert _error_code(response) == "validation_error"


# ------------------------------------------------------------------- update


def test_update_project_partial(api_client: TestClient) -> None:
    created = _create(api_client, description="Old text")
    response = api_client.patch(
        f"{BASE}/{created['id']}", json={"name": "Renamed", "status": "IN_PROGRESS"}
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["name"], body["status"], body["description"]) == (
        "Renamed",
        "IN_PROGRESS",
        "Old text",
    )
    assert body["updated_at"] >= created["updated_at"]


def test_update_project_can_clear_description(api_client: TestClient) -> None:
    created = _create(api_client, description="Old text")
    body = api_client.patch(f"{BASE}/{created['id']}", json={"description": None}).json()
    assert body["description"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": None},
        {"name": ""},
        {"status": None},
        {"status": "ARCHIVED"},
        {"status": "DONE"},
        {"project_type": "SPACESHIP"},
        {"unknown": 1},
    ],
)
def test_update_project_rejects_invalid_input(
    api_client: TestClient, payload: dict[str, Any]
) -> None:
    created = _create(api_client)
    response = api_client.patch(f"{BASE}/{created['id']}", json=payload)
    assert response.status_code == 422


def test_update_missing_project_returns_404(api_client: TestClient) -> None:
    response = api_client.patch(f"{BASE}/{MISSING_ID}", json={"name": "X"})
    assert response.status_code == 404


def test_update_archived_project_returns_409(api_client: TestClient) -> None:
    created = _create(api_client)
    api_client.post(f"{BASE}/{created['id']}/archive")
    response = api_client.patch(f"{BASE}/{created['id']}", json={"name": "X"})
    assert response.status_code == 409
    assert _error_code(response) == "project_archived"


# --------------------------------------------------------- archive / restore


def test_archive_and_restore_round_trip(api_client: TestClient) -> None:
    created = _create(api_client, status="IN_PROGRESS")
    archived = api_client.post(f"{BASE}/{created['id']}/archive")
    assert archived.status_code == 200
    body = archived.json()
    assert body["status"] == "ARCHIVED"
    assert body["status_before_archive"] == "IN_PROGRESS"
    assert body["archived_at"] is not None

    restored = api_client.post(f"{BASE}/{created['id']}/restore")
    assert restored.status_code == 200
    body = restored.json()
    assert body["status"] == "IN_PROGRESS"
    assert body["status_before_archive"] is None
    assert body["archived_at"] is None
    assert api_client.patch(f"{BASE}/{created['id']}", json={"name": "Editable"}).status_code == 200


def test_archive_twice_returns_409(api_client: TestClient) -> None:
    created = _create(api_client)
    api_client.post(f"{BASE}/{created['id']}/archive")
    response = api_client.post(f"{BASE}/{created['id']}/archive")
    assert response.status_code == 409
    assert _error_code(response) == "project_already_archived"


def test_restore_non_archived_returns_409(api_client: TestClient) -> None:
    created = _create(api_client)
    response = api_client.post(f"{BASE}/{created['id']}/restore")
    assert response.status_code == 409
    assert _error_code(response) == "project_not_archived"


@pytest.mark.parametrize("action", ["archive", "restore"])
def test_archive_restore_missing_project_returns_404(api_client: TestClient, action: str) -> None:
    assert api_client.post(f"{BASE}/{MISSING_ID}/{action}").status_code == 404


# ------------------------------------------------------------------- delete


def test_delete_archived_project_without_requirements(api_client: TestClient) -> None:
    created = _create(api_client)
    api_client.post(f"{BASE}/{created['id']}/archive")
    response = api_client.delete(f"{BASE}/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert api_client.get(f"{BASE}/{created['id']}").status_code == 404


def test_delete_active_project_returns_409(api_client: TestClient) -> None:
    created = _create(api_client)
    response = api_client.delete(f"{BASE}/{created['id']}")
    assert response.status_code == 409
    assert _error_code(response) == "project_not_archived"
    assert api_client.get(f"{BASE}/{created['id']}").status_code == 200


def test_delete_archived_project_with_requirements_returns_409(api_client: TestClient) -> None:
    created = _create(api_client)
    _add_requirement(api_client, created["id"])
    api_client.post(f"{BASE}/{created['id']}/archive")
    response = api_client.delete(f"{BASE}/{created['id']}")
    assert response.status_code == 409
    assert _error_code(response) == "project_has_requirements"
    assert response.json()["error"]["details"]["requirement_count"] == 1


def test_delete_missing_project_returns_404(api_client: TestClient) -> None:
    assert api_client.delete(f"{BASE}/{MISSING_ID}").status_code == 404
