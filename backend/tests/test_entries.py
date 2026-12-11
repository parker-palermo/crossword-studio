import pytest

from app.core.entries import extract_entries
from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle


def test_numbering() -> None:
    puzzle = Puzzle(Grid(2, 3))
    entries = extract_entries(puzzle)
    assert [(e.number, e.key.direction) for e in entries] == [
        (1, Direction.ACROSS),
        (1, Direction.DOWN),
        (2, Direction.DOWN),
        (3, Direction.DOWN),
        (4, Direction.ACROSS),
    ]
    assert entries[0].cells == ((0, 0), (0, 1), (0, 2))
    assert entries[1].cells == ((0, 0), (1, 0))


def test_blocks_and_singletons() -> None:
    puzzle = Puzzle(Grid(1, 6))
    for col in (1, 4):
        puzzle.grid.set(0, col, Cell(blocked=True))
    entries = extract_entries(puzzle)
    assert len(entries) == 1
    assert entries[0].cells == ((0, 2), (0, 3))
    assert entries[0].number == 1


@pytest.mark.parametrize("blocked", [False, True])
def test_no_entries(blocked: bool) -> None:
    puzzle = Puzzle(Grid(1, 1))
    puzzle.grid.set(0, 0, Cell(blocked=blocked))
    assert extract_entries(puzzle) == []


def test_rebus_and_clue() -> None:
    puzzle = Puzzle(Grid(1, 3))
    puzzle.grid.set(0, 0, Cell("th"))
    puzzle.grid.set(0, 2, Cell("e"))
    key = EntryKey(0, 0, Direction.ACROSS)
    puzzle.set_clue(key, "Example")
    entry = extract_entries(puzzle)[0]
    assert entry.tokens == ("TH", "", "E")
    assert entry.pattern == "TH.E"
    assert entry.length == 3
    assert not entry.complete
    assert entry.clue == "Example"
    puzzle.grid.set(0, 1, Cell("R"))
    updated = extract_entries(puzzle)[0]
    assert updated.complete
    assert updated.pattern == "THRE"
    assert entry.pattern == "TH.E"


def test_renumbering_preserves_clue_key() -> None:
    puzzle = Puzzle(Grid(2, 3))
    key = EntryKey(1, 0, Direction.ACROSS)
    puzzle.set_clue(key, "Second row")
    assert extract_entries(puzzle)[-1].number == 4
    puzzle.grid.set(0, 2, Cell(blocked=True))
    entry = extract_entries(puzzle)[-1]
    assert entry.number == 3
    assert entry.key == key
    assert entry.clue == "Second row"
