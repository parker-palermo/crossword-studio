"""Tests for structural and editorial crossword validation."""

from copy import deepcopy

import pytest

from app.core.entries import extract_entries
from app.core.models import Cell, Direction, EntryKey, Grid, Puzzle
from app.core.validation import (
    IssueCode,
    Severity,
    ValidationOptions,
    ValidationReport,
    validate_puzzle,
)


def make_puzzle(*rows: str) -> Puzzle:
    puzzle = Puzzle(Grid(len(rows), len(rows[0])))

    for r, row in enumerate(rows):
        for c, char in enumerate(row):
            puzzle.grid.set(
                r,
                c,
                Cell(
                    answer="" if char in "#." else char,
                    blocked=char == "#",
                ),
            )

    return puzzle


def codes(report: ValidationReport) -> set[IssueCode]:
    return {issue.code for issue in report.issues}


def completed_puzzle() -> Puzzle:
    puzzle = make_puzzle("APE", "COD", "TEN")

    for entry in extract_entries(puzzle):
        puzzle.set_clue(entry.key, f"Clue {entry.pattern}")

    return puzzle


def test_valid_completed_puzzle() -> None:
    report = validate_puzzle(completed_puzzle())
    assert report.valid
    assert report.ready
    assert not report.errors
    assert not report.warnings


def test_empty_grid() -> None:
    report = validate_puzzle(make_puzzle("##", "##"))
    assert codes(report) == {IssueCode.EMPTY_GRID}
    assert not report.valid
    assert not report.ready


def test_disconnected_grid() -> None:
    puzzle = make_puzzle("AB#CD", "EF#GH")
    report = validate_puzzle(puzzle)

    issue = next(i for i in report.issues if i.code == IssueCode.DISCONNECTED)

    assert issue.severity == Severity.ERROR
    assert issue.cells == ((0, 3), (0, 4), (1, 3), (1, 4))


def test_diagonal_cells_not_connected() -> None:
    report = validate_puzzle(make_puzzle("A#", "#B"))
    assert IssueCode.DISCONNECTED in codes(report)


def test_connected_grid() -> None:
    report = validate_puzzle(make_puzzle("ABC", "D#E", "FGH"))
    assert IssueCode.DISCONNECTED not in codes(report)


def test_short_entry() -> None:
    report = validate_puzzle(make_puzzle("AB"))
    issue = next(i for i in report.errors if i.code == IssueCode.SHORT_ENTRY)

    assert issue.cells == ((0, 0), (0, 1))
    assert issue.entries == (EntryKey(0, 0, Direction.ACROSS),)


def test_singleton_unchecked() -> None:
    report = validate_puzzle(make_puzzle("A"))
    assert IssueCode.UNCHECKED in codes(report)


def test_unchecked_cells() -> None:
    report = validate_puzzle(make_puzzle("ABC"))

    issue = next(i for i in report.errors if i.code == IssueCode.UNCHECKED)

    assert issue.cells == ((0, 0), (0, 1), (0, 2))


def test_rectangular_symmetry() -> None:
    report = validate_puzzle(make_puzzle("#ABC", "DEF#"))

    assert IssueCode.ASYMMETRIC not in codes(report)


def test_asymmetry() -> None:
    report = validate_puzzle(make_puzzle("#ABC", "DEFG"))

    issue = next(i for i in report.warnings if i.code == IssueCode.ASYMMETRIC)

    assert issue.cells == ((0, 0), (1, 3))


def test_duplicate_answers() -> None:
    report = validate_puzzle(make_puzzle("CAT", "CAT"))

    issue = next(i for i in report.warnings if i.code == IssueCode.DUPLICATE)

    assert len(issue.entries) == 2
    assert len(issue.cells) == 6


def test_incomplete_not_duplicate() -> None:
    report = validate_puzzle(make_puzzle("C.T", "C.T"))

    assert IssueCode.INCOMPLETE in codes(report)
    assert IssueCode.DUPLICATE not in codes(report)


def test_incomplete_coordinates() -> None:
    report = validate_puzzle(make_puzzle("A.C"))

    issue = next(i for i in report.warnings if i.code == IssueCode.INCOMPLETE)

    assert issue.cells == ((0, 1),)


def test_missing_clue() -> None:
    puzzle = completed_puzzle()
    puzzle.clues.clear()

    report = validate_puzzle(puzzle)

    assert report.valid
    assert not report.ready
    assert codes(report) == {IssueCode.MISSING_CLUE}
    assert len(report.warnings) == 6


def test_whitespace_clue() -> None:
    puzzle = completed_puzzle()
    key = next(iter(puzzle.clues))
    puzzle.set_clue(key, "   ")

    assert IssueCode.MISSING_CLUE in codes(validate_puzzle(puzzle))


def test_orphaned_clue() -> None:
    puzzle = make_puzzle("ABC")
    key = EntryKey(0, 0, Direction.ACROSS)
    puzzle.set_clue(key, "Example")

    puzzle.grid.set(0, 0, Cell(blocked=True))
    report = validate_puzzle(puzzle)

    issue = next(i for i in report.warnings if i.code == IssueCode.ORPHANED_CLUE)

    assert issue.entries == (key,)
    assert key in puzzle.clues


def test_relaxed_options() -> None:
    puzzle = make_puzzle("..#AA")

    options = ValidationOptions(
        min_entry_length=2,
        require_connected=False,
        require_checked=False,
        check_symmetry=False,
        check_duplicates=False,
        check_incomplete=False,
        check_missing_clues=False,
        check_orphaned_clues=False,
    )

    puzzle.clues[EntryKey(0, 2, Direction.DOWN)] = "Orphan"

    assert validate_puzzle(puzzle, options).ready


@pytest.mark.parametrize("length", [-1, 0, 1])
def test_invalid_options(length: int) -> None:
    with pytest.raises(ValueError):
        ValidationOptions(min_entry_length=length)


def test_rebus_length_counts_squares() -> None:
    puzzle = make_puzzle("AB")
    puzzle.grid.set(0, 0, Cell("THE"))

    report = validate_puzzle(puzzle)

    assert IssueCode.SHORT_ENTRY in codes(report)
    assert IssueCode.INCOMPLETE not in codes(report)


def test_duplicate_rebus_answer() -> None:
    puzzle = make_puzzle("AB#CD")

    puzzle.grid.set(0, 0, Cell("CA"))
    puzzle.grid.set(0, 1, Cell("T"))
    puzzle.grid.set(0, 3, Cell("C"))
    puzzle.grid.set(0, 4, Cell("AT"))

    assert IssueCode.DUPLICATE in codes(validate_puzzle(puzzle))


def test_validation_does_not_mutate_puzzle() -> None:
    puzzle = completed_puzzle()
    original = deepcopy(puzzle)

    validate_puzzle(puzzle)

    assert puzzle == original


def test_deterministic_validation() -> None:
    puzzle = make_puzzle("AB#CD", "E.#GH")

    assert validate_puzzle(puzzle) == validate_puzzle(puzzle)


def test_empty_grid_cannot_disable_error() -> None:
    options = ValidationOptions(
        require_connected=False,
        require_checked=False,
        check_symmetry=False,
    )

    assert not validate_puzzle(make_puzzle("#"), options).valid
