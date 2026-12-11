"""HTTP integration tests for crossword operations."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(database_path=tmp_path / "puzzles.sqlite3")
    with TestClient(create_app(settings)) as http:
        yield http


def test_empty_library(client: TestClient) -> None:
    response = client.get("/api/puzzles")

    assert response.status_code == 200
    assert response.json() == []


def test_create_default(client: TestClient) -> None:
    response = client.post("/api/puzzles", json={})

    assert response.status_code == 201
    data = response.json()

    assert data["puzzle"]["rows"] == 15
    assert data["puzzle"]["cols"] == 15
    assert data["summary"]["title"] == "Untitled crossword"


def test_create_custom(client: TestClient) -> None:
    response = client.post(
        "/api/puzzles",
        json={
            "title": "Example",
            "author": "Author",
            "rows": 3,
            "cols": 4,
        },
    )

    assert response.status_code == 201
    data = response.json()

    assert data["puzzle"]["rows"] == 3
    assert data["puzzle"]["cols"] == 4
    assert data["summary"]["author"] == "Author"


@pytest.mark.parametrize(
    "body",
    [
        {"rows": 0},
        {"cols": -1},
        {"rows": True},
        {"rows": "3"},
        {"rows": 1000, "cols": 1000},
        {"title": 1},
        {"unknown": True},
    ],
)
def test_invalid_create(
    client: TestClient,
    body: dict[str, object],
) -> None:
    response = client.post("/api/puzzles", json=body)

    assert response.status_code == 422
    assert client.get("/api/puzzles").json() == []


def test_create_and_retrieve(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]

    response = client.get(f"/api/puzzles/{puzzle_id}")

    assert response.status_code == 200
    assert response.json() == created


def test_search(client: TestClient) -> None:
    first = client.post("/api/puzzles", json={"title": "Paris"}).json()

    client.post("/api/puzzles", json={"title": "London"})

    response = client.get("/api/puzzles", params={"q": "PARIS"})

    assert response.status_code == 200
    assert response.json() == [first["summary"]]
    assert len(client.get("/api/puzzles").json()) == 2


def test_update(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]

    puzzle = created["puzzle"]
    puzzle["title"] = "Updated"
    puzzle["cells"][0][0]["answer"] = "TH"
    puzzle["cells"][0][0]["color"] = "#FFC0CB"
    puzzle["cells"][0][0]["circled"] = True

    response = client.put(
        f"/api/puzzles/{puzzle_id}",
        json={"puzzle": puzzle},
    )

    assert response.status_code == 200
    assert response.json()["puzzle"] == puzzle
    assert response.json()["summary"]["title"] == "Updated"
    assert client.get(f"/api/puzzles/{puzzle_id}").json() == response.json()


def test_invalid_update_is_atomic(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]
    original = client.get(f"/api/puzzles/{puzzle_id}").json()

    puzzle = created["puzzle"]
    puzzle["cells"][0][0]["answer"] = "123"

    response = client.put(
        f"/api/puzzles/{puzzle_id}",
        json={"puzzle": puzzle},
    )

    assert response.status_code == 422
    assert client.get(f"/api/puzzles/{puzzle_id}").json() == original


def test_rename(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]

    response = client.patch(
        f"/api/puzzles/{puzzle_id}",
        json={"title": "Renamed"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed"

    saved = client.get(f"/api/puzzles/{puzzle_id}").json()
    assert saved["puzzle"]["title"] == "Renamed"


@pytest.mark.parametrize("body", [None, {}, {"title": "Custom"}])
def test_duplicate(
    client: TestClient,
    body: dict[str, object] | None,
) -> None:
    created = client.post("/api/puzzles", json={"title": "Original"}).json()

    puzzle_id = created["summary"]["id"]
    endpoint = f"/api/puzzles/{puzzle_id}/duplicate"

    response = (
        client.post(endpoint) if body is None else client.post(endpoint, json=body)
    )

    assert response.status_code == 201

    duplicate = response.json()
    assert duplicate["id"] != puzzle_id
    assert duplicate["title"] == ("Custom" if body else "Original (copy)")

    assert len(client.get("/api/puzzles").json()) == 2


def test_delete(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]

    response = client.delete(f"/api/puzzles/{puzzle_id}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/api/puzzles/{puzzle_id}").status_code == 404
    assert client.get("/api/puzzles").json() == []


@pytest.mark.parametrize(
    "method,suffix,body",
    [
        ("GET", "", None),
        ("DELETE", "", None),
        ("PATCH", "", {"title": "Missing"}),
        ("POST", "/duplicate", {}),
    ],
)
def test_missing_puzzle(
    client: TestClient,
    method: str,
    suffix: str,
    body: dict[str, object] | None,
) -> None:
    response = client.request(
        method,
        f"/api/puzzles/missing{suffix}",
        json=body,
    )

    assert response.status_code == 404


def test_missing_update(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()

    response = client.put(
        "/api/puzzles/missing",
        json={"puzzle": created["puzzle"]},
    )

    assert response.status_code == 404


def test_entries(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 3, "cols": 3},
    ).json()

    puzzle = created["puzzle"]

    for col, letter in enumerate("CAT"):
        puzzle["cells"][0][col]["answer"] = letter

    puzzle["clues"] = [
        {
            "row": 0,
            "col": 0,
            "direction": "across",
            "clue": "Feline",
        }
    ]

    response = client.post("/api/entries", json={"puzzle": puzzle})

    assert response.status_code == 200
    entries = response.json()

    assert len(entries) == 6
    assert entries[0]["number"] == 1
    assert entries[0]["direction"] == "across"
    assert entries[0]["pattern"] == "CAT"
    assert entries[0]["tokens"] == ["C", "A", "T"]
    assert entries[0]["complete"]
    assert entries[0]["clue"] == "Feline"
    assert entries[0]["length"] == 3
    assert entries[0]["cells"] == [[0, 0], [0, 1], [0, 2]]


def test_validate_draft(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 3, "cols": 3},
    ).json()

    response = client.post(
        "/api/validate",
        json={"puzzle": created["puzzle"]},
    )

    assert response.status_code == 200
    report = response.json()

    assert report["valid"]
    assert not report["ready"]
    assert report["error_count"] == 0
    assert report["warning_count"] == 12


def test_validate_structural_errors(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 1, "cols": 2},
    ).json()

    response = client.post(
        "/api/validate",
        json={"puzzle": created["puzzle"]},
    )

    assert response.status_code == 200
    report = response.json()

    assert not report["valid"]
    assert report["error_count"] == 2
    assert {i["code"] for i in report["issues"]} >= {
        "short_entry",
        "unchecked",
    }


def test_validation_options(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 1, "cols": 2},
    ).json()

    response = client.post(
        "/api/validate",
        json={
            "puzzle": created["puzzle"],
            "min_entry_length": 2,
            "require_checked": False,
            "check_incomplete": False,
            "check_missing_clues": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["ready"]


@pytest.mark.parametrize("endpoint", ["/api/entries", "/api/validate"])
def test_invalid_puzzle(
    client: TestClient,
    endpoint: str,
) -> None:
    response = client.post(endpoint, json={"puzzle": {}})

    assert response.status_code == 422


def test_invalid_validation_options(client: TestClient) -> None:
    created = client.post("/api/puzzles", json={}).json()

    response = client.post(
        "/api/validate",
        json={
            "puzzle": created["puzzle"],
            "min_entry_length": 1,
        },
    )

    assert response.status_code == 422


def test_openapi_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert {
        "/api/health",
        "/api/puzzles",
        "/api/puzzles/{puzzle_id}",
        "/api/puzzles/{puzzle_id}/duplicate",
        "/api/entries",
        "/api/validate",
    } <= paths.keys()


def test_save_new_puzzle(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 3, "cols": 3},
    ).json()

    puzzle = created["puzzle"]
    puzzle["title"] = "Saved crossword"
    puzzle["cells"][0][0]["answer"] = "ABC"
    puzzle["cells"][0][0]["color"] = "#FFC0CB"
    puzzle["cells"][0][0]["circled"] = True

    response = client.post(
        "/api/puzzles/save",
        json={"puzzle": puzzle},
    )

    assert response.status_code == 201

    saved = response.json()
    assert saved["puzzle"] == puzzle
    assert saved["summary"]["id"] != created["summary"]["id"]

    retrieved = client.get(f"/api/puzzles/{saved['summary']['id']}")

    assert retrieved.json() == saved


def test_save_invalid_puzzle(client: TestClient) -> None:
    response = client.post(
        "/api/puzzles/save",
        json={"puzzle": {}},
    )

    assert response.status_code == 422
    assert client.get("/api/puzzles").json() == []


def test_invalid_structure_can_be_saved(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 1, "cols": 2},
    ).json()

    puzzle = created["puzzle"]
    puzzle["title"] = "Unfinished draft"

    validation = client.post(
        "/api/validate",
        json={"puzzle": puzzle},
    ).json()

    assert not validation["valid"]
    assert not validation["ready"]
    assert validation["error_count"] > 0

    response = client.post(
        "/api/puzzles/save",
        json={"puzzle": puzzle},
    )

    assert response.status_code == 201

    saved = response.json()
    puzzle_id = saved["summary"]["id"]

    retrieved = client.get(f"/api/puzzles/{puzzle_id}")

    assert retrieved.status_code == 200
    assert retrieved.json()["puzzle"] == puzzle

    puzzle["title"] = "Updated unfinished draft"

    updated = client.put(
        f"/api/puzzles/{puzzle_id}",
        json={"puzzle": puzzle},
    )

    assert updated.status_code == 200
    assert updated.json()["puzzle"] == puzzle


def test_symmetry_validation_is_optional(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 5, "cols": 5},
    ).json()

    puzzle = created["puzzle"]
    puzzle["cells"][0][0]["blocked"] = True

    enabled = client.post(
        "/api/validate",
        json={
            "puzzle": puzzle,
            "check_symmetry": True,
        },
    )

    disabled = client.post(
        "/api/validate",
        json={
            "puzzle": puzzle,
            "check_symmetry": False,
        },
    )

    assert enabled.status_code == 200
    assert disabled.status_code == 200

    enabled_codes = {issue["code"] for issue in enabled.json()["issues"]}

    disabled_codes = {issue["code"] for issue in disabled.json()["issues"]}

    assert "asymmetric" in enabled_codes
    assert "asymmetric" not in disabled_codes


def test_asymmetric_puzzle_can_be_saved(client: TestClient) -> None:
    created = client.post(
        "/api/puzzles",
        json={"rows": 5, "cols": 5},
    ).json()

    puzzle = created["puzzle"]
    puzzle["cells"][0][0]["blocked"] = True

    response = client.post(
        "/api/puzzles/save",
        json={"puzzle": puzzle},
    )

    assert response.status_code == 201

    saved = response.json()
    puzzle_id = saved["summary"]["id"]

    retrieved = client.get(f"/api/puzzles/{puzzle_id}")

    assert retrieved.status_code == 200
    assert retrieved.json()["puzzle"] == puzzle
