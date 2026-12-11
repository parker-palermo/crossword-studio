"""Integration tests for automatic CSV import dispatch."""

import pytest

from app.core.answer_csv import AnswerSpec
from app.core.csv_import import import_csv
from app.core.grid_csv import dumps_grid
from app.core.models import Grid, Puzzle


def test_answer_import() -> None:
    result = import_csv("answer,clue\nCAT,Animal\n")
    assert result == [AnswerSpec("CAT", "Animal")]


def test_positioned_import() -> None:
    result = import_csv("row,col,direction,answer,clue\n1,1,across,CAT,Animal\n")

    assert isinstance(result, Puzzle)
    assert result.grid.get(0, 0).answer == "C"
    assert result.grid.cols == 3


def test_grid_import() -> None:
    puzzle = Puzzle(Grid(3, 4))
    assert import_csv(dumps_grid(puzzle)) == puzzle


def test_invalid_import() -> None:
    with pytest.raises(ValueError):
        import_csv("invalid,format\n")
