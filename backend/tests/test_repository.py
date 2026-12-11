"""Integration tests for SQLite puzzle persistence."""

import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle
from app.storage.repository import (
    PuzzleNotFoundError,
    PuzzleRepository,
)


@pytest.fixture
def repo(tmp_path: Path) -> PuzzleRepository:
    return PuzzleRepository(tmp_path / "library.sqlite3")


def example(title: str = "Example") -> Puzzle:
    puzzle = Puzzle(Grid(2, 3), title=title, author="Parker")
    puzzle.grid.set(0, 0, Cell("CDG", color="#FFC0CB", circled=True))
    puzzle.grid.set(1, 1, Cell(blocked=True))
    puzzle.clues[EntryKey(0, 0, Direction.ACROSS)] = "Airport"
    return puzzle


def test_create(repo: PuzzleRepository) -> None:
    puzzle = example()
    summary = repo.create(puzzle)

    assert UUID(summary.id).version == 4
    assert summary.title == puzzle.title
    assert summary.author == puzzle.author
    assert summary.created_at == summary.updated_at
    assert len(repo.list_puzzles()) == 1


def test_get_round_trip(repo: PuzzleRepository) -> None:
    puzzle = example()
    summary = repo.create(puzzle)
    restored = repo.get(summary.id)

    assert restored.summary == summary
    assert restored.puzzle == puzzle
    assert restored.puzzle is not puzzle


def test_reopen_database(repo: PuzzleRepository) -> None:
    puzzle = example()
    summary = repo.create(puzzle)

    reopened = PuzzleRepository(repo.path)

    assert reopened.get(summary.id).puzzle == puzzle


def test_empty_library(repo: PuzzleRepository) -> None:
    assert repo.list_puzzles() == []


def test_multiple_puzzles(repo: PuzzleRepository) -> None:
    first = repo.create(example())
    second = repo.create(example())

    assert first.id != second.id
    assert {p.id for p in repo.list_puzzles()} == {first.id, second.id}


def test_list_order(repo: PuzzleRepository) -> None:
    first = repo.create(example("First"))
    second = repo.create(example("Second"))

    expected = sorted(
        [first, second],
        key=lambda p: p.id,
    )
    expected.sort(key=lambda p: p.updated_at, reverse=True)

    assert repo.list_puzzles() == expected


def test_update(repo: PuzzleRepository) -> None:
    original = repo.create(example())
    puzzle = repo.get(original.id).puzzle
    puzzle.title = "Revised"
    puzzle.author = "New author"
    puzzle.grid.set(0, 1, Cell("A"))

    updated = repo.update(original.id, puzzle)

    assert updated.id == original.id
    assert updated.created_at == original.created_at
    assert updated.updated_at >= original.updated_at
    assert updated.title == "Revised"
    assert updated.author == "New author"
    assert repo.get(original.id).puzzle == puzzle


def test_rename(repo: PuzzleRepository) -> None:
    puzzle = example()
    summary = repo.create(puzzle)
    renamed = repo.rename(summary.id, "New title")

    assert renamed.id == summary.id
    assert renamed.title == "New title"

    puzzle.title = "New title"
    assert repo.get(summary.id).puzzle == puzzle


@pytest.mark.parametrize("title", [None, "Custom title", ""])
def test_duplicate(
    repo: PuzzleRepository,
    title: str | None,
) -> None:
    original = repo.create(example())
    duplicate = repo.duplicate(original.id, title)

    assert original.id != duplicate.id
    assert duplicate.title == ("Example (copy)" if title is None else title)

    copied = repo.get(duplicate.id).puzzle
    copied.grid.set(0, 0, Cell("X"))
    repo.update(duplicate.id, copied)

    assert repo.get(original.id).puzzle == example()


def test_delete(repo: PuzzleRepository) -> None:
    first = repo.create(example("First"))
    second = repo.create(example("Second"))

    repo.delete(first.id)

    assert repo.list_puzzles() == [second]

    with pytest.raises(PuzzleNotFoundError):
        repo.get(first.id)


@pytest.mark.parametrize(
    "operation",
    ["get", "update", "delete", "rename", "duplicate"],
)
def test_missing_puzzle(
    repo: PuzzleRepository,
    operation: str,
) -> None:
    with pytest.raises(PuzzleNotFoundError):
        if operation == "get":
            repo.get("missing")
        elif operation == "update":
            repo.update("missing", example())
        elif operation == "delete":
            repo.delete("missing")
        elif operation == "rename":
            repo.rename("missing", "New title")
        else:
            repo.duplicate("missing")


def test_search(repo: PuzzleRepository) -> None:
    paris = repo.create(example("Voyage à Paris"))
    repo.create(example("London"))

    assert repo.search("PARIS") == [paris]
    assert repo.search("  paris  ") == [paris]
    assert len(repo.search("parker")) == 2
    assert repo.search("missing") == []
    assert repo.search("") == repo.list_puzzles()


def test_unicode_search(repo: PuzzleRepository) -> None:
    summary = repo.create(example("Été français"))

    assert repo.search("ÉTÉ") == [summary]


def test_sql_injection_is_literal(repo: PuzzleRepository) -> None:
    title = "'; DROP TABLE puzzles; --"
    summary = repo.create(example(title))

    assert repo.get(summary.id).puzzle.title == title
    assert repo.search(title) == [summary]

    repo.create(example())
    assert len(repo.list_puzzles()) == 2


def test_utc_timestamp(repo: PuzzleRepository) -> None:
    summary = repo.create(example())

    for value in (summary.created_at, summary.updated_at):
        assert datetime.fromisoformat(value).tzinfo is not None
        assert value.endswith("+00:00")


def test_saved_object_is_independent(
    repo: PuzzleRepository,
) -> None:
    puzzle = example()
    summary = repo.create(puzzle)

    puzzle.title = "Unsaved change"

    assert repo.get(summary.id).puzzle.title == "Example"


def test_create_parent_directories(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "library" / "puzzles.db"
    PuzzleRepository(path)

    assert path.is_file()


def test_unsupported_database_version(tmp_path: Path) -> None:
    path = tmp_path / "future.db"
    connection = sqlite3.connect(path)

    try:
        connection.execute("PRAGMA user_version = 999")
    finally:
        connection.close()

    with pytest.raises(ValueError, match="Unsupported database version"):
        PuzzleRepository(path)


def test_transaction_rollback(repo: PuzzleRepository) -> None:
    with pytest.raises(RuntimeError), repo._connection() as connection:
        connection.execute(
            """
            INSERT INTO puzzles VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("test", "Title", "", "{}", "now", "now"),
        )
        raise RuntimeError("Simulated write failure")

    assert repo.list_puzzles() == []


def test_database_schema_version(repo: PuzzleRepository) -> None:
    with repo._connection() as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]

    assert version == 1


def test_corrupted_payload(repo: PuzzleRepository) -> None:
    summary = repo.create(example())

    with repo._connection() as connection:
        connection.execute(
            "UPDATE puzzles SET payload = ? WHERE id = ?",
            ("invalid JSON", summary.id),
        )

    with pytest.raises(ValueError, match="Invalid puzzle JSON"):
        repo.get(summary.id)
