"""Tests for lossless CSV interchange and format detection."""

import csv
import io

import pytest

from app.core.grid_csv import (
    FIELDS,
    CsvFormat,
    detect_csv_format,
    dumps_grid,
    loads_grid,
)
from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle


def example() -> Puzzle:
    puzzle = Puzzle(
        Grid(2, 3),
        title='Voyage, "Paris"',
        author="André",
    )

    puzzle.grid.set(
        0,
        0,
        Cell("TH", color="#FFC0CB", circled=True),
    )
    puzzle.grid.set(0, 1, Cell("R"))
    puzzle.grid.set(1, 1, Cell(blocked=True))

    puzzle.clues[EntryKey(0, 0, Direction.ACROSS)] = (
        'Clue with "quotes", commas\nand newlines'
    )
    puzzle.clues[EntryKey(1, 1, Direction.DOWN)] = "Orphan"

    return puzzle


def records() -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(dumps_grid(example()))))


def encode(rows: list[dict[str, str]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def test_round_trip() -> None:
    puzzle = example()
    assert loads_grid(dumps_grid(puzzle)) == puzzle


def test_independent_objects() -> None:
    puzzle = example()
    restored = loads_grid(dumps_grid(puzzle))

    restored.grid.set(0, 0, Cell("X"))

    assert puzzle.grid.get(0, 0).answer == "TH"


def test_empty_draft() -> None:
    puzzle = Puzzle(Grid(1, 1))
    assert loads_grid(dumps_grid(puzzle)) == puzzle


def test_all_blocks() -> None:
    puzzle = Puzzle(Grid(1, 1))
    puzzle.grid.set(0, 0, Cell(blocked=True))
    assert loads_grid(dumps_grid(puzzle)) == puzzle


def test_deterministic_export() -> None:
    puzzle = example()
    before = dumps_grid(puzzle)

    puzzle.clues = dict(reversed(list(puzzle.clues.items())))

    assert dumps_grid(puzzle) == before


@pytest.mark.parametrize(
    "payload,expected",
    [
        ("answer,clue\n", CsvFormat.ANSWERS),
        ("CLUE, ANSWER\n", CsvFormat.ANSWERS),
        ("answer,clue,theme\n", CsvFormat.ANSWERS),
        (
            "row,col,direction,answer,clue\n",
            CsvFormat.POSITIONED,
        ),
        (",".join(FIELDS) + "\n", CsvFormat.GRID),
    ],
)
def test_format_detection(payload: str, expected: CsvFormat) -> None:
    assert detect_csv_format(payload) == expected


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "unknown\n",
        "answer,answer,clue\n",
        "answer,clue,unknown\n",
        '"unclosed',
    ],
)
def test_invalid_header(payload: str) -> None:
    with pytest.raises(ValueError):
        detect_csv_format(payload)


def test_bom() -> None:
    payload = "\ufeff" + dumps_grid(example())
    assert loads_grid(payload) == example()


def test_reordered_records() -> None:
    assert loads_grid(encode(list(reversed(records())))) == example()


def test_missing_metadata() -> None:
    with pytest.raises(ValueError, match="Missing metadata"):
        loads_grid(encode(records()[1:]))


def test_duplicate_metadata() -> None:
    rows = records()

    with pytest.raises(ValueError, match="Duplicate metadata"):
        loads_grid(encode(rows + [rows[0]]))


def test_duplicate_cell() -> None:
    rows = records()

    with pytest.raises(ValueError, match="Duplicate cell"):
        loads_grid(encode(rows + [rows[1]]))


def test_missing_cell() -> None:
    rows = records()
    del rows[1]

    with pytest.raises(ValueError, match="Missing or out-of-bounds"):
        loads_grid(encode(rows))


def test_duplicate_clue() -> None:
    rows = records()

    with pytest.raises(ValueError, match="Duplicate clue"):
        loads_grid(encode(rows + [rows[-1]]))


@pytest.mark.parametrize(
    "field,value",
    [
        ("rows", "0"),
        ("cols", "-1"),
        ("rows", "100001"),
        ("rows", "invalid"),
        ("version", "999"),
    ],
)
def test_invalid_metadata(field: str, value: str) -> None:
    rows = records()
    rows[0][field] = value

    with pytest.raises(ValueError):
        loads_grid(encode(rows))


@pytest.mark.parametrize(
    "field,value",
    [
        ("row", "0"),
        ("col", "-1"),
        ("row", "100"),
        ("blocked", "maybe"),
        ("circled", "yes"),
        ("answer", "123"),
        ("color", "pink"),
        ("kind", "invalid"),
        ("title", "Unexpected"),
    ],
)
def test_invalid_cells(field: str, value: str) -> None:
    rows = records()
    rows[1][field] = value

    with pytest.raises(ValueError):
        loads_grid(encode(rows))


def test_wrong_format() -> None:
    with pytest.raises(ValueError, match="Expected complete-grid"):
        loads_grid("answer,clue\nCAT,Animal\n")


def test_size_limit() -> None:
    with pytest.raises(ValueError, match="too large"):
        loads_grid("x" * 20_000_001)


@pytest.mark.parametrize("line", ["cell,1\n", "," * 20 + "\n"])
def test_incorrect_columns(line: str) -> None:
    with pytest.raises(ValueError, match="Incorrect number"):
        loads_grid(",".join(FIELDS) + "\n" + line)
