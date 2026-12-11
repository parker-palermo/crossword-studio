"""SQLite persistence for the local crossword library."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.core.models import Puzzle
from app.core.serialization import dumps_puzzle, loads_puzzle

DATABASE_VERSION = 1
DEFAULT_DATABASE = Path("data/puzzles/crosswords.sqlite3")


class PuzzleNotFoundError(LookupError):
    """Raised when a requested puzzle does not exist."""


@dataclass(frozen=True, slots=True)
class PuzzleSummary:
    id: str
    title: str
    author: str
    created_at: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class SavedPuzzle:
    summary: PuzzleSummary
    puzzle: Puzzle


def _timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


class PuzzleRepository:
    def __init__(self, path: str | Path = DEFAULT_DATABASE) -> None:
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute("PRAGMA user_version").fetchone()[0]

            if version == 0:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS puzzles (
                        id TEXT PRIMARY KEY NOT NULL,
                        title TEXT NOT NULL,
                        author TEXT NOT NULL,
                        payload TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_puzzles_updated
                    ON puzzles(updated_at)
                    """
                )
                connection.execute("PRAGMA user_version = 1")
            elif version != DATABASE_VERSION:
                raise ValueError(f"Unsupported database version: {version}")

    @staticmethod
    def _summary(row: sqlite3.Row) -> PuzzleSummary:
        return PuzzleSummary(
            id=str(row["id"]),
            title=str(row["title"]),
            author=str(row["author"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def create(self, puzzle: Puzzle) -> PuzzleSummary:
        payload = dumps_puzzle(puzzle)
        puzzle_id = str(uuid4())
        timestamp = _timestamp()

        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO puzzles
                    (id, title, author, payload, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    puzzle_id,
                    puzzle.title,
                    puzzle.author,
                    payload,
                    timestamp,
                    timestamp,
                ),
            )

        return PuzzleSummary(
            puzzle_id,
            puzzle.title,
            puzzle.author,
            timestamp,
            timestamp,
        )

    def get(self, puzzle_id: str) -> SavedPuzzle:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM puzzles WHERE id = ?",
                (puzzle_id,),
            ).fetchone()

        if row is None:
            raise PuzzleNotFoundError(puzzle_id)

        return SavedPuzzle(
            self._summary(row),
            loads_puzzle(str(row["payload"])),
        )

    def list_puzzles(self) -> list[PuzzleSummary]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, title, author, created_at, updated_at
                FROM puzzles
                ORDER BY updated_at DESC, id ASC
                """
            ).fetchall()

        return [self._summary(row) for row in rows]

    def update(
        self,
        puzzle_id: str,
        puzzle: Puzzle,
    ) -> PuzzleSummary:
        payload = dumps_puzzle(puzzle)

        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE puzzles
                SET title = ?, author = ?, payload = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    puzzle.title,
                    puzzle.author,
                    payload,
                    _timestamp(),
                    puzzle_id,
                ),
            )

            if cursor.rowcount == 0:
                raise PuzzleNotFoundError(puzzle_id)

            row = connection.execute(
                "SELECT * FROM puzzles WHERE id = ?",
                (puzzle_id,),
            ).fetchone()

        return self._summary(row)

    def rename(
        self,
        puzzle_id: str,
        title: str,
    ) -> PuzzleSummary:
        saved = self.get(puzzle_id)
        saved.puzzle.title = title
        return self.update(puzzle_id, saved.puzzle)

    def duplicate(
        self,
        puzzle_id: str,
        title: str | None = None,
    ) -> PuzzleSummary:
        saved = self.get(puzzle_id)
        saved.puzzle.title = f"{saved.puzzle.title} (copy)" if title is None else title
        return self.create(saved.puzzle)

    def delete(self, puzzle_id: str) -> None:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM puzzles WHERE id = ?",
                (puzzle_id,),
            )

            if cursor.rowcount == 0:
                raise PuzzleNotFoundError(puzzle_id)

    def search(self, query: str) -> list[PuzzleSummary]:
        normalized = query.strip().casefold()

        return [
            summary
            for summary in self.list_puzzles()
            if normalized in summary.title.casefold()
            or normalized in summary.author.casefold()
        ]
