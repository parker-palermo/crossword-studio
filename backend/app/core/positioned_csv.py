"""Reconstruct crossword puzzles from positioned CSV entries."""

import csv
import io
import re
from dataclasses import dataclass

from app.core.entries import extract_entries
from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle
from app.core.serialization import MAX_CELLS

REQUIRED = {"row", "col", "direction", "answer", "clue"}
OPTIONAL = {"color", "circled"}
MAX_CHARS = 2_000_000
MAX_ROWS = 10_000

type Coordinate = tuple[int, int]


@dataclass(frozen=True, slots=True)
class PositionedEntry:
    key: EntryKey
    tokens: tuple[str, ...]
    clue: str
    color: str | None
    circled: bool

    def coordinates(self) -> tuple[Coordinate, ...]:
        dr = int(self.key.direction == Direction.DOWN)
        dc = int(self.key.direction == Direction.ACROSS)

        return tuple(
            (self.key.row + i * dr, self.key.col + i * dc)
            for i in range(len(self.tokens))
        )


def tokenize_answer(answer: str) -> tuple[str, ...]:
    """Parse letters and bracketed rebus cells."""
    normalized = answer.strip()

    if not re.fullmatch(
        r"(?:[A-Za-z]|\[[A-Za-z]+\])+",
        normalized,
    ):
        raise ValueError("Invalid answer or rebus notation")

    tokens = tuple(
        token.strip("[]").upper()
        for token in re.findall(
            r"\[[A-Za-z]+\]|[A-Za-z]",
            normalized,
        )
    )

    if len(tokens) < 2:
        raise ValueError("An entry must occupy at least two squares")

    return tokens


def _parse(record: dict[str, str]) -> PositionedEntry:
    row = int(record["row"])
    col = int(record["col"])

    if row < 1 or col < 1:
        raise ValueError("CSV coordinates must be positive")

    key = EntryKey(
        row - 1,
        col - 1,
        Direction(record["direction"].strip().lower()),
    )

    color = record.get("color", "").strip().upper() or None
    raw_circle = record.get("circled", "").strip().lower()

    if raw_circle not in ("", "false", "true", "0", "1"):
        raise ValueError("Circled must be true or false")

    circled = raw_circle in ("true", "1")

    Cell(color=color, circled=circled)

    return PositionedEntry(
        key,
        tokenize_answer(record["answer"]),
        record["clue"],
        color,
        circled,
    )


def parse_positioned(payload: str) -> list[PositionedEntry]:
    """Parse and validate positioned CSV records."""
    if len(payload) > MAX_CHARS:
        raise ValueError("CSV is too large")

    reader = csv.reader(
        io.StringIO(payload.removeprefix("\ufeff"), newline=""),
        strict=True,
    )

    result: list[PositionedEntry] = []
    seen: set[EntryKey] = set()
    errors: list[str] = []

    try:
        header = [name.strip().lower() for name in next(reader, [])]

        if (
            not REQUIRED.issubset(header)
            or len(header) != len(set(header))
            or set(header) - REQUIRED - OPTIONAL
        ):
            raise ValueError("Invalid positioned CSV header")

        for index, values in enumerate(reader, start=1):
            if index > MAX_ROWS:
                raise ValueError("Too many CSV records")

            if not values or all(not v.strip() for v in values):
                continue

            try:
                if len(values) != len(header):
                    raise ValueError("Incorrect number of columns")

                entry = _parse(dict(zip(header, values, strict=True)))

                if entry.key in seen:
                    raise ValueError("Duplicate entry position")

                seen.add(entry.key)
                result.append(entry)

            except ValueError as exc:
                errors.append(f"Line {reader.line_num}: {exc}")

    except csv.Error as exc:
        raise ValueError(f"Line {reader.line_num}: {exc}") from exc

    if errors:
        raise ValueError("\n".join(errors))

    return result


def build_positioned(
    entries: list[PositionedEntry],
    *,
    rows: int | None = None,
    cols: int | None = None,
    title: str = "Imported crossword",
    author: str = "",
) -> Puzzle:
    """Construct a puzzle from explicitly positioned entries."""
    if not entries:
        raise ValueError("No positioned entries supplied")

    placements: dict[Coordinate, Cell] = {}
    keys: set[EntryKey] = set()

    for entry in entries:
        if entry.key in keys:
            raise ValueError("Duplicate entry position")

        keys.add(entry.key)

        for coordinate, token in zip(
            entry.coordinates(),
            entry.tokens,
            strict=True,
        ):
            previous = placements.get(coordinate)

            if previous is not None:
                if previous.answer != token:
                    raise ValueError(f"Conflicting intersection at {coordinate}")

                if (
                    previous.color is not None
                    and entry.color is not None
                    and previous.color != entry.color
                ):
                    raise ValueError(f"Conflicting colors at {coordinate}")

            placements[coordinate] = Cell(
                token,
                color=(entry.color or (previous.color if previous else None)),
                circled=(entry.circled or (previous.circled if previous else False)),
            )

    required_rows = max(r for r, _ in placements) + 1
    required_cols = max(c for _, c in placements) + 1

    rows = required_rows if rows is None else rows
    cols = required_cols if cols is None else cols

    if rows < required_rows or cols < required_cols or rows * cols > MAX_CELLS:
        raise ValueError("Invalid or insufficient grid dimensions")

    grid = Grid(rows, cols)
    blocked = Cell(blocked=True)

    for r in range(rows):
        for c in range(cols):
            grid.set(r, c, placements.get((r, c), blocked))

    puzzle = Puzzle(grid, title=title, author=author)

    actual = {entry.key: entry for entry in extract_entries(puzzle)}

    for entry in entries:
        extracted = actual.get(entry.key)

        if extracted is None or extracted.cells != entry.coordinates():
            raise ValueError(f"Entry does not match grid geometry: {entry.key}")

        puzzle.set_clue(entry.key, entry.clue)

    return puzzle


def loads_positioned(
    payload: str,
    *,
    rows: int | None = None,
    cols: int | None = None,
    title: str = "Imported crossword",
    author: str = "",
) -> Puzzle:
    return build_positioned(
        parse_positioned(payload),
        rows=rows,
        cols=cols,
        title=title,
        author=author,
    )
