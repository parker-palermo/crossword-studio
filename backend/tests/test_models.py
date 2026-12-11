from dataclasses import FrozenInstanceError

import pytest

from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle


def test_cell() -> None:
    assert Cell("th", color="#ff00AA", circled=True).answer == "TH"
    assert Cell().answer == ""
    assert Cell(blocked=True).blocked


@pytest.mark.parametrize("answer", ["A1", " ", "é", "A-B"])
def test_invalid_answer(answer: str) -> None:
    with pytest.raises(ValueError):
        Cell(answer)


@pytest.mark.parametrize("color", ["pink", "#xyzxyz", "#123", "1234567"])
def test_invalid_color(color: str) -> None:
    with pytest.raises(ValueError):
        Cell(color=color)


def test_blocked() -> None:
    for cell in [Cell("A"), Cell(color="#123456"), Cell(circled=True)]:
        with pytest.raises(ValueError):
            Cell(cell.answer, True, cell.color, cell.circled)


def test_immutable() -> None:
    with pytest.raises(FrozenInstanceError):
        Cell().answer = "X"


@pytest.mark.parametrize("rows,cols", [(0, 2), (2, 0), (-1, 2)])
def test_dimensions(rows: int, cols: int) -> None:
    with pytest.raises(ValueError):
        Grid(rows, cols)


def test_rectangular_grid() -> None:
    grid = Grid(2, 3)
    grid.set(1, 2, Cell("Z"))
    assert grid.get(1, 2).answer == "Z"
    assert grid.get(0, 2) == Cell()
    assert Grid(2, 3).get(1, 2) == Cell()


@pytest.mark.parametrize("row,col", [(-1, 0), (0, -1), (2, 0), (0, 3)])
def test_bounds(row: int, col: int) -> None:
    grid = Grid(2, 3)
    with pytest.raises(IndexError):
        grid.get(row, col)
    with pytest.raises(IndexError):
        grid.set(row, col, Cell())


def test_clues() -> None:
    puzzle = Puzzle(Grid(2, 3))
    across = EntryKey(0, 0, Direction.ACROSS)
    down = EntryKey(0, 0, Direction.DOWN)
    puzzle.set_clue(across, "First")
    puzzle.set_clue(down, "Second")
    assert puzzle.clues == {across: "First", down: "Second"}
    assert not Puzzle(Grid(2, 3)).clues
    puzzle.grid.set(1, 1, Cell(blocked=True))
    with pytest.raises(ValueError):
        puzzle.set_clue(EntryKey(1, 1, Direction.DOWN), "Invalid")
    with pytest.raises(ValueError):
        EntryKey(-1, 0, Direction.ACROSS)
