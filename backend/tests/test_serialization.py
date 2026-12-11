import json

import pytest

from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle
from app.core.serialization import dumps_puzzle, loads_puzzle


def example() -> Puzzle:
    puzzle = Puzzle(Grid(2, 3), title="Voyage à Paris", author="Parker")
    puzzle.grid.set(0, 0, Cell("CDG", color="#FFC0CB", circled=True))
    puzzle.grid.set(1, 1, Cell(blocked=True))
    puzzle.clues[EntryKey(0, 0, Direction.ACROSS)] = 'Airport, "Paris"'
    puzzle.clues[EntryKey(1, 1, Direction.DOWN)] = "Orphaned clue"
    return puzzle


def test_round_trip() -> None:
    puzzle = example()
    restored = loads_puzzle(dumps_puzzle(puzzle))
    assert restored == puzzle
    assert restored is not puzzle
    restored.grid.set(0, 0, Cell("A"))
    assert puzzle.grid.get(0, 0).answer == "CDG"


def test_empty_draft() -> None:
    puzzle = Puzzle(Grid(1, 1))
    assert loads_puzzle(dumps_puzzle(puzzle)) == puzzle


def test_deterministic_output() -> None:
    puzzle = example()
    before = dumps_puzzle(puzzle)
    puzzle.clues = dict(reversed(list(puzzle.clues.items())))
    assert dumps_puzzle(puzzle) == before


@pytest.mark.parametrize("payload", ["", "{", "null", "[]", "{}"])
def test_invalid_json(payload: str) -> None:
    with pytest.raises(ValueError, match="Invalid puzzle JSON"):
        loads_puzzle(payload)


@pytest.mark.parametrize(
    "key,value",
    [
        ("version", 2),
        ("version", True),
        ("rows", 0),
        ("rows", 100_001),
        ("cols", 0),
        ("cols", 2.5),
        ("title", None),
        ("author", 42),
        ("cells", []),
        ("cells", [[], []]),
        ("clues", {}),
    ],
)
def test_invalid_fields(key: str, value: object) -> None:
    data = json.loads(dumps_puzzle(example()))
    data[key] = value
    with pytest.raises(ValueError, match="Invalid puzzle JSON"):
        loads_puzzle(json.dumps(data))


@pytest.mark.parametrize(
    "key,value",
    [
        ("answer", "A1"),
        ("blocked", True),
        ("blocked", 1),
        ("color", "pink"),
        ("circled", "true"),
    ],
)
def test_invalid_cells(key: str, value: object) -> None:
    data = json.loads(dumps_puzzle(example()))
    data["cells"][0][0][key] = value
    with pytest.raises(ValueError, match="Invalid puzzle JSON"):
        loads_puzzle(json.dumps(data))


@pytest.mark.parametrize(
    "key,value",
    [("row", -1), ("col", True), ("direction", "diagonal"), ("clue", 1)],
)
def test_invalid_clues(key: str, value: object) -> None:
    data = json.loads(dumps_puzzle(example()))
    data["clues"][0][key] = value
    with pytest.raises(ValueError, match="Invalid puzzle JSON"):
        loads_puzzle(json.dumps(data))


def test_duplicate_clues() -> None:
    data = json.loads(dumps_puzzle(example()))
    data["clues"].append(data["clues"][0])
    with pytest.raises(ValueError, match="Duplicate clue key"):
        loads_puzzle(json.dumps(data))
