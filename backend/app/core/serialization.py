"""Versioned JSON representation of crossword puzzles."""

import json
from dataclasses import asdict

from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle

SCHEMA_VERSION = 1
MAX_CELLS = 100_000


def _expect[T](value: object, kind: type[T]) -> T:
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ValueError(f"Expected {kind.__name__}")
    return value


def _object(value: object) -> dict[str, object]:
    return _expect(value, dict)


def _array(value: object) -> list[object]:
    return _expect(value, list)


def _cell(value: object) -> Cell:
    data = _object(value)
    color = data["color"]
    return Cell(
        answer=_expect(data["answer"], str),
        blocked=_expect(data["blocked"], bool),
        color=None if color is None else _expect(color, str),
        circled=_expect(data["circled"], bool),
    )


def dumps_puzzle(puzzle: Puzzle) -> str:
    """Serialize without losing decorations or orphaned clues."""
    grid = puzzle.grid
    data = {
        "version": SCHEMA_VERSION,
        "title": puzzle.title,
        "author": puzzle.author,
        "rows": grid.rows,
        "cols": grid.cols,
        "cells": [
            [asdict(grid.get(r, c)) for c in range(grid.cols)] for r in range(grid.rows)
        ],
        "clues": [
            {
                "row": key.row,
                "col": key.col,
                "direction": key.direction.value,
                "clue": clue,
            }
            for key, clue in sorted(
                puzzle.clues.items(),
                key=lambda item: (item[0].row, item[0].col, item[0].direction),
            )
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def loads_puzzle(payload: str) -> Puzzle:
    """Reconstruct a puzzle, rejecting malformed or unsupported data."""
    try:
        data = _object(json.loads(payload))
        if _expect(data["version"], int) != SCHEMA_VERSION:
            raise ValueError("Unsupported schema version")
        rows = _expect(data["rows"], int)
        cols = _expect(data["cols"], int)
        if rows < 1 or cols < 1 or rows * cols > MAX_CELLS:
            raise ValueError("Invalid grid dimensions")
        cells = _array(data["cells"])
        if len(cells) != rows:
            raise ValueError("Incorrect row count")
        grid = Grid(rows, cols)
        for r, raw_row in enumerate(cells):
            row = _array(raw_row)
            if len(row) != cols:
                raise ValueError("Incorrect column count")
            for c, raw_cell in enumerate(row):
                grid.set(r, c, _cell(raw_cell))
        puzzle = Puzzle(
            grid=grid,
            title=_expect(data["title"], str),
            author=_expect(data["author"], str),
        )
        for raw_clue in _array(data["clues"]):
            clue = _object(raw_clue)
            key = EntryKey(
                _expect(clue["row"], int),
                _expect(clue["col"], int),
                Direction(_expect(clue["direction"], str)),
            )
            if key in puzzle.clues:
                raise ValueError("Duplicate clue key")
            puzzle.clues[key] = _expect(clue["clue"], str)
        return puzzle
    except (KeyError, ValueError) as exc:
        raise ValueError(f"Invalid puzzle JSON: {exc}") from exc
