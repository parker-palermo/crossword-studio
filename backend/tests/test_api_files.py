"""HTTP integration tests for crossword file transfers."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.grid_csv import dumps_grid, loads_grid
from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle
from app.core.serialization import dumps_puzzle, loads_puzzle
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(database_path=tmp_path / "files.db")

    with TestClient(create_app(settings)) as http:
        yield http


def example() -> Puzzle:
    puzzle = Puzzle(
        Grid(3, 4),
        title="Voyage à Paris",
        author="Example author",
    )

    puzzle.grid.set(0, 0, Cell("TH", color="#FFC0CB", circled=True))
    puzzle.grid.set(0, 1, Cell("R"))
    puzzle.grid.set(0, 2, Cell("E"))
    puzzle.grid.set(0, 3, Cell("E"))
    puzzle.grid.set(1, 1, Cell(blocked=True))

    puzzle.set_clue(
        EntryKey(0, 0, Direction.ACROSS),
        'Number, with "quotes"\nand a newline',
    )

    return puzzle


def test_answer_csv_import(client: TestClient) -> None:
    response = client.post(
        "/api/import/csv",
        files={
            "file": (
                "answers.csv",
                "answer,clue\nCAT,Animal\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "kind": "answers",
        "answers": [
            {
                "answer": "CAT",
                "clue": "Animal",
                "color": None,
                "circled": False,
                "theme": False,
            }
        ],
    }

    assert client.get("/api/puzzles").json() == []


def test_positioned_csv_import(client: TestClient) -> None:
    payload = (
        "row,col,direction,answer,clue\n1,1,across,CAT,Animal\n1,1,down,CAR,Vehicle\n"
    )

    response = client.post(
        "/api/import/csv",
        files={"file": ("positioned.csv", payload, "text/csv")},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["kind"] == "puzzle"

    puzzle_id = data["summary"]["id"]
    saved = client.get(f"/api/puzzles/{puzzle_id}").json()

    assert saved["puzzle"] == data["puzzle"]
    assert len(client.get("/api/puzzles").json()) == 1


def test_grid_csv_import(client: TestClient) -> None:
    puzzle = example()

    response = client.post(
        "/api/import/csv",
        files={
            "file": (
                "grid.csv",
                dumps_grid(puzzle),
                "text/csv",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["kind"] == "puzzle"
    assert data["summary"]["title"] == puzzle.title

    puzzle_id = data["summary"]["id"]
    exported = client.get(f"/api/puzzles/{puzzle_id}/export/csv")

    assert exported.status_code == 200
    assert loads_grid(exported.text) == puzzle


def test_json_import(client: TestClient) -> None:
    puzzle = example()

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "puzzle.json",
                dumps_puzzle(puzzle),
                "application/json",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["kind"] == "puzzle"

    exported = client.get(f"/api/puzzles/{data['summary']['id']}/export/json")

    assert exported.status_code == 200
    assert loads_puzzle(exported.text) == puzzle


@pytest.mark.parametrize(
    "extension,media_type",
    [
        ("csv", "text/csv"),
        ("json", "application/json"),
    ],
)
def test_download_headers(
    client: TestClient,
    extension: str,
    media_type: str,
) -> None:
    created = client.post("/api/puzzles", json={}).json()
    puzzle_id = created["summary"]["id"]

    response = client.get(f"/api/puzzles/{puzzle_id}/export/{extension}")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(media_type)

    assert response.headers["content-disposition"] == (
        f'attachment; filename="crossword.{extension}"'
    )


@pytest.mark.parametrize("extension", ["csv", "json"])
def test_missing_export(
    client: TestClient,
    extension: str,
) -> None:
    response = client.get(f"/api/puzzles/missing/export/{extension}")

    assert response.status_code == 404


@pytest.mark.parametrize(
    "extension,payload",
    [
        ("csv", "invalid,header"),
        ("csv", "answer,clue\n123,Invalid"),
        ("json", "not JSON"),
        ("json", "{}"),
    ],
)
def test_invalid_import(
    client: TestClient,
    extension: str,
    payload: str,
) -> None:
    response = client.post(
        f"/api/import/{extension}",
        files={"file": (f"invalid.{extension}", payload)},
    )

    assert response.status_code == 422
    assert client.get("/api/puzzles").json() == []


@pytest.mark.parametrize("extension", ["csv", "json"])
def test_invalid_encoding(
    client: TestClient,
    extension: str,
) -> None:
    response = client.post(
        f"/api/import/{extension}",
        files={"file": ("invalid", b"\xff\xfe\xfa")},
    )

    assert response.status_code == 422
    assert "UTF-8" in response.json()["detail"]


@pytest.mark.parametrize("extension", ["csv", "json"])
def test_upload_limit(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    extension: str,
) -> None:
    monkeypatch.setattr(
        "app.api.files.MAX_UPLOAD_BYTES",
        100,
    )

    response = client.post(
        f"/api/import/{extension}",
        files={"file": ("large", b"x" * 101)},
    )

    assert response.status_code == 413
    assert client.get("/api/puzzles").json() == []


@pytest.mark.parametrize("extension", ["csv", "json"])
def test_missing_file(
    client: TestClient,
    extension: str,
) -> None:
    response = client.post(f"/api/import/{extension}")

    assert response.status_code == 422


def test_json_bom(client: TestClient) -> None:
    payload = "\ufeff" + dumps_puzzle(example())

    response = client.post(
        "/api/import/json",
        files={"file": ("puzzle.json", payload)},
    )

    assert response.status_code == 201


def test_csv_bom(client: TestClient) -> None:
    response = client.post(
        "/api/import/csv",
        files={
            "file": (
                "answers.csv",
                "\ufeffanswer,clue\nCAT,Animal\n",
            )
        },
    )

    assert response.status_code == 200


def test_cross_format_round_trip(client: TestClient) -> None:
    puzzle = example()

    imported = client.post(
        "/api/import/json",
        files={"file": ("puzzle.json", dumps_puzzle(puzzle))},
    )

    assert imported.status_code == 201
    puzzle_id = imported.json()["summary"]["id"]

    csv_response = client.get(f"/api/puzzles/{puzzle_id}/export/csv")

    assert csv_response.status_code == 200

    reimported = client.post(
        "/api/import/csv",
        files={"file": ("puzzle.csv", csv_response.content)},
    )

    assert reimported.status_code == 201

    new_id = reimported.json()["summary"]["id"]
    assert new_id != puzzle_id

    json_response = client.get(f"/api/puzzles/{new_id}/export/json")

    assert json_response.status_code == 200
    assert loads_puzzle(json_response.text) == puzzle
    assert len(client.get("/api/puzzles").json()) == 2


def test_openapi_file_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert {
        "/api/import/csv",
        "/api/import/json",
        "/api/puzzles/{puzzle_id}/export/csv",
        "/api/puzzles/{puzzle_id}/export/json",
    } <= paths.keys()
