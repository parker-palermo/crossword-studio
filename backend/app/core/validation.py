"""Structural and editorial crossword validation."""

from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from app.core.entries import Entry, extract_entries
from app.core.models import Direction, EntryKey, Puzzle

type Coordinate = tuple[int, int]


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class IssueCode(StrEnum):
    EMPTY_GRID = "empty_grid"
    DISCONNECTED = "disconnected"
    SHORT_ENTRY = "short_entry"
    UNCHECKED = "unchecked"
    ASYMMETRIC = "asymmetric"
    DUPLICATE = "duplicate"
    INCOMPLETE = "incomplete"
    MISSING_CLUE = "missing_clue"
    ORPHANED_CLUE = "orphaned_clue"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: IssueCode
    severity: Severity
    message: str
    cells: tuple[Coordinate, ...] = ()
    entries: tuple[EntryKey, ...] = ()


@dataclass(frozen=True, slots=True)
class ValidationOptions:
    min_entry_length: int = 3
    require_connected: bool = True
    require_checked: bool = True
    check_symmetry: bool = True
    check_duplicates: bool = True
    check_incomplete: bool = True
    check_missing_clues: bool = True
    check_orphaned_clues: bool = True

    def __post_init__(self) -> None:
        if self.min_entry_length < 2:
            raise ValueError("Minimum entry length must be at least two")


@dataclass(frozen=True, slots=True)
class ValidationReport:
    issues: tuple[ValidationIssue, ...]

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity == Severity.ERROR)

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity == Severity.WARNING)

    @property
    def valid(self) -> bool:
        return not self.errors

    @property
    def ready(self) -> bool:
        return not self.issues


def _connected_components(
    cells: set[Coordinate],
) -> list[tuple[Coordinate, ...]]:
    remaining = set(cells)
    components: list[tuple[Coordinate, ...]] = []

    for start in sorted(cells):
        if start not in remaining:
            continue

        remaining.remove(start)
        stack = [start]
        component = [start]

        while stack:
            row, col = stack.pop()

            for neighbor in (
                (row - 1, col),
                (row + 1, col),
                (row, col - 1),
                (row, col + 1),
            ):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    stack.append(neighbor)
                    component.append(neighbor)

        components.append(tuple(sorted(component)))

    return components


def _structural_issues(
    puzzle: Puzzle,
    entries: list[Entry],
    options: ValidationOptions,
) -> list[ValidationIssue]:
    grid = puzzle.grid
    issues: list[ValidationIssue] = []

    open_cells = {
        (r, c)
        for r in range(grid.rows)
        for c in range(grid.cols)
        if not grid.get(r, c).blocked
    }

    if not open_cells:
        return [
            ValidationIssue(
                IssueCode.EMPTY_GRID,
                Severity.ERROR,
                "The grid has no open cells.",
            )
        ]

    if options.require_connected:
        components = _connected_components(open_cells)

        if len(components) > 1:
            largest = max(components, key=len)
            disconnected = open_cells.difference(largest)

            issues.append(
                ValidationIssue(
                    IssueCode.DISCONNECTED,
                    Severity.ERROR,
                    f"Grid has {len(components)} disconnected regions.",
                    tuple(sorted(disconnected)),
                )
            )

    for entry in entries:
        if entry.length < options.min_entry_length:
            issues.append(
                ValidationIssue(
                    IssueCode.SHORT_ENTRY,
                    Severity.ERROR,
                    f"Entry {entry.number} {entry.key.direction} "
                    f"has only {entry.length} squares.",
                    entry.cells,
                    (entry.key,),
                )
            )

    if options.require_checked:
        across = {
            cell
            for entry in entries
            if entry.key.direction == Direction.ACROSS
            for cell in entry.cells
        }

        down = {
            cell
            for entry in entries
            if entry.key.direction == Direction.DOWN
            for cell in entry.cells
        }

        unchecked = open_cells - (across & down)

        if unchecked:
            issues.append(
                ValidationIssue(
                    IssueCode.UNCHECKED,
                    Severity.ERROR,
                    f"{len(unchecked)} squares are not fully checked.",
                    tuple(sorted(unchecked)),
                )
            )

    if options.check_symmetry:
        asymmetric = tuple(
            sorted(
                (r, c)
                for r in range(grid.rows)
                for c in range(grid.cols)
                if grid.get(r, c).blocked
                != grid.get(
                    grid.rows - 1 - r,
                    grid.cols - 1 - c,
                ).blocked
            )
        )

        if asymmetric:
            issues.append(
                ValidationIssue(
                    IssueCode.ASYMMETRIC,
                    Severity.WARNING,
                    "Block pattern lacks 180-degree rotational symmetry.",
                    asymmetric,
                )
            )

    return issues


def _editorial_issues(
    puzzle: Puzzle,
    entries: list[Entry],
    options: ValidationOptions,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    answers: dict[str, list[Entry]] = defaultdict(list)

    for entry in entries:
        if entry.complete:
            answers[entry.pattern].append(entry)

        elif options.check_incomplete:
            issues.append(
                ValidationIssue(
                    IssueCode.INCOMPLETE,
                    Severity.WARNING,
                    f"Entry {entry.number} {entry.key.direction} is incomplete.",
                    tuple(
                        cell
                        for cell, token in zip(entry.cells, entry.tokens, strict=True)
                        if not token
                    ),
                    (entry.key,),
                )
            )

        if options.check_missing_clues and not entry.clue.strip():
            issues.append(
                ValidationIssue(
                    IssueCode.MISSING_CLUE,
                    Severity.WARNING,
                    f"Entry {entry.number} {entry.key.direction} has no clue.",
                    entry.cells,
                    (entry.key,),
                )
            )

    if options.check_duplicates:
        for answer, matches in sorted(answers.items()):
            if len(matches) > 1:
                issues.append(
                    ValidationIssue(
                        IssueCode.DUPLICATE,
                        Severity.WARNING,
                        f"Answer {answer} appears {len(matches)} times.",
                        tuple(
                            sorted({cell for entry in matches for cell in entry.cells})
                        ),
                        tuple(entry.key for entry in matches),
                    )
                )

    if options.check_orphaned_clues:
        active_keys = {entry.key for entry in entries}

        for key in puzzle.clues:
            if key not in active_keys:
                issues.append(
                    ValidationIssue(
                        IssueCode.ORPHANED_CLUE,
                        Severity.WARNING,
                        "Clue no longer corresponds to an active entry.",
                        (),
                        (key,),
                    )
                )

    return issues


def validate_puzzle(
    puzzle: Puzzle,
    options: ValidationOptions | None = None,
) -> ValidationReport:
    """Report crossword issues without modifying the puzzle."""
    if options is None:
        options = ValidationOptions()

    entries = extract_entries(puzzle)

    issues = _structural_issues(puzzle, entries, options)
    issues.extend(_editorial_issues(puzzle, entries, options))

    return ValidationReport(tuple(issues))
