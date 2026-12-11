"""Derive numbered entries from the current crossword grid."""

from dataclasses import dataclass

from app.core.models import Direction, EntryKey, Grid, Puzzle


@dataclass(frozen=True, slots=True)
class Entry:
    number: int
    key: EntryKey
    cells: tuple[tuple[int, int], ...]
    tokens: tuple[str, ...]
    clue: str

    @property
    def length(self) -> int:
        return len(self.cells)

    @property
    def pattern(self) -> str:
        return "".join(token or "." for token in self.tokens)

    @property
    def complete(self) -> bool:
        return all(self.tokens)


def _open(grid: Grid, row: int, col: int) -> bool:
    return (
        0 <= row < grid.rows and 0 <= col < grid.cols and not grid.get(row, col).blocked
    )


def extract_entries(puzzle: Puzzle) -> list[Entry]:
    """Number maximal runs of at least two cells in row-major order."""
    grid = puzzle.grid
    entries: list[Entry] = []
    number = 0
    for row in range(grid.rows):
        for col in range(grid.cols):
            if not _open(grid, row, col):
                continue
            starts = []
            for direction, dr, dc in (
                (Direction.ACROSS, 0, 1),
                (Direction.DOWN, 1, 0),
            ):
                if not _open(grid, row - dr, col - dc) and _open(
                    grid, row + dr, col + dc
                ):
                    starts.append((direction, dr, dc))
            if not starts:
                continue
            number += 1
            for direction, dr, dc in starts:
                cells: list[tuple[int, int]] = []
                r, c = row, col
                while _open(grid, r, c):
                    cells.append((r, c))
                    r, c = r + dr, c + dc
                key = EntryKey(row, col, direction)
                entries.append(
                    Entry(
                        number=number,
                        key=key,
                        cells=tuple(cells),
                        tokens=tuple(grid.get(r, c).answer for r, c in cells),
                        clue=puzzle.clues.get(key, ""),
                    )
                )
    return entries
