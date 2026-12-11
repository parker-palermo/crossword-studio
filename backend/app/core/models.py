"""Core crossword data structures."""

from dataclasses import dataclass, field
from enum import StrEnum


class Direction(StrEnum):
    ACROSS = "across"
    DOWN = "down"


@dataclass(frozen=True, slots=True)
class Cell:
    answer: str = ""
    blocked: bool = False
    color: str | None = None
    circled: bool = False

    def __post_init__(self) -> None:
        if self.answer and not (self.answer.isascii() and self.answer.isalpha()):
            raise ValueError("Answer must contain only ASCII letters")
        if self.blocked and (self.answer or self.color is not None or self.circled):
            raise ValueError("Blocked cells cannot contain answers or decorations")
        if self.color is not None and (
            len(self.color) != 7
            or self.color[0] != "#"
            or any(c not in "0123456789abcdefABCDEF" for c in self.color[1:])
        ):
            raise ValueError("Color must be a #RRGGBB string")
        object.__setattr__(self, "answer", self.answer.upper())


@dataclass(slots=True)
class Grid:
    rows: int
    cols: int
    _cells: list[list[Cell]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.rows < 1 or self.cols < 1:
            raise ValueError("Grid dimensions must be positive")
        self._cells = [[Cell() for _ in range(self.cols)] for _ in range(self.rows)]

    def _check(self, row: int, col: int) -> None:
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise IndexError("Cell coordinates out of bounds")

    def get(self, row: int, col: int) -> Cell:
        self._check(row, col)
        return self._cells[row][col]

    def set(self, row: int, col: int, cell: Cell) -> None:
        self._check(row, col)
        self._cells[row][col] = cell


@dataclass(frozen=True, slots=True)
class EntryKey:
    row: int
    col: int
    direction: Direction

    def __post_init__(self) -> None:
        if self.row < 0 or self.col < 0:
            raise ValueError("Entry coordinates must be nonnegative")


@dataclass(slots=True)
class Puzzle:
    grid: Grid
    title: str = "Untitled crossword"
    author: str = ""
    clues: dict[EntryKey, str] = field(default_factory=dict)

    def set_clue(self, key: EntryKey, clue: str) -> None:
        if self.grid.get(key.row, key.col).blocked:
            raise ValueError("Clue cannot start at a blocked cell")
        self.clues[key] = clue
