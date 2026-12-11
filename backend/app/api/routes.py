"""HTTP endpoints for crossword construction and persistence."""

import json
from dataclasses import asdict
from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.core.entries import extract_entries
from app.core.models import Grid, Puzzle
from app.core.serialization import MAX_CELLS, dumps_puzzle, loads_puzzle
from app.core.validation import ValidationOptions, validate_puzzle
from app.storage.repository import (
    PuzzleNotFoundError,
    PuzzleRepository,
    PuzzleSummary,
)

router = APIRouter(prefix="/api")


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CreatePuzzleRequest(ApiModel):
    title: str = "Untitled crossword"
    author: str = ""
    rows: int = Field(default=15, ge=1)
    cols: int = Field(default=15, ge=1)


class PuzzleRequest(ApiModel):
    puzzle: dict[str, object]


class RenameRequest(ApiModel):
    title: str


class DuplicateRequest(ApiModel):
    title: str | None = None


class ValidationRequest(PuzzleRequest):
    min_entry_length: int = Field(default=3, ge=2)
    require_connected: bool = True
    require_checked: bool = True
    check_symmetry: bool = True
    check_duplicates: bool = True
    check_incomplete: bool = True
    check_missing_clues: bool = True
    check_orphaned_clues: bool = True


class PuzzleResponse(ApiModel):
    summary: PuzzleSummary
    puzzle: dict[str, object]


class EntryResponse(ApiModel):
    number: int
    row: int
    col: int
    direction: str
    cells: list[tuple[int, int]]
    tokens: list[str]
    clue: str
    length: int
    pattern: str
    complete: bool


class ValidationResponse(ApiModel):
    valid: bool
    ready: bool
    error_count: int
    warning_count: int
    issues: list[dict[str, object]]


def get_repository(request: Request) -> PuzzleRepository:
    return cast(PuzzleRepository, request.app.state.repository)


Repository = Annotated[PuzzleRepository, Depends(get_repository)]


def _decode(data: dict[str, object]) -> Puzzle:
    try:
        return loads_puzzle(json.dumps(data))
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


def _encode(puzzle: Puzzle) -> dict[str, object]:
    return cast(dict[str, object], json.loads(dumps_puzzle(puzzle)))


def _not_found(puzzle_id: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail=f"Puzzle not found: {puzzle_id}",
    )


@router.get("/puzzles")
def list_puzzles(
    repo: Repository,
    q: str | None = None,
) -> list[PuzzleSummary]:
    return repo.list_puzzles() if q is None else repo.search(q)


@router.post("/puzzles", status_code=201)
def create_puzzle(
    body: CreatePuzzleRequest,
    repo: Repository,
) -> PuzzleResponse:
    if body.rows * body.cols > MAX_CELLS:
        raise HTTPException(
            status_code=422,
            detail="Grid exceeds maximum cell count",
        )

    puzzle = Puzzle(
        Grid(body.rows, body.cols),
        title=body.title,
        author=body.author,
    )

    return PuzzleResponse(
        summary=repo.create(puzzle),
        puzzle=_encode(puzzle),
    )


@router.get("/puzzles/{puzzle_id}")
def get_puzzle(
    puzzle_id: str,
    repo: Repository,
) -> PuzzleResponse:
    try:
        saved = repo.get(puzzle_id)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc

    return PuzzleResponse(
        summary=saved.summary,
        puzzle=_encode(saved.puzzle),
    )


@router.put("/puzzles/{puzzle_id}")
def update_puzzle(
    puzzle_id: str,
    body: PuzzleRequest,
    repo: Repository,
) -> PuzzleResponse:
    puzzle = _decode(body.puzzle)

    try:
        summary = repo.update(puzzle_id, puzzle)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc

    return PuzzleResponse(
        summary=summary,
        puzzle=_encode(puzzle),
    )


@router.patch("/puzzles/{puzzle_id}")
def rename_puzzle(
    puzzle_id: str,
    body: RenameRequest,
    repo: Repository,
) -> PuzzleSummary:
    try:
        return repo.rename(puzzle_id, body.title)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc


@router.delete("/puzzles/{puzzle_id}", status_code=204)
def delete_puzzle(
    puzzle_id: str,
    repo: Repository,
) -> Response:
    try:
        repo.delete(puzzle_id)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc

    return Response(status_code=204)


@router.post("/puzzles/{puzzle_id}/duplicate", status_code=201)
def duplicate_puzzle(
    puzzle_id: str,
    repo: Repository,
    body: DuplicateRequest | None = None,
) -> PuzzleSummary:
    try:
        return repo.duplicate(
            puzzle_id,
            None if body is None else body.title,
        )
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc


@router.post("/entries")
def get_entries(body: PuzzleRequest) -> list[EntryResponse]:
    puzzle = _decode(body.puzzle)

    return [
        EntryResponse(
            number=entry.number,
            row=entry.key.row,
            col=entry.key.col,
            direction=entry.key.direction.value,
            cells=list(entry.cells),
            tokens=list(entry.tokens),
            clue=entry.clue,
            length=entry.length,
            pattern=entry.pattern,
            complete=entry.complete,
        )
        for entry in extract_entries(puzzle)
    ]


@router.post("/validate")
def validate(body: ValidationRequest) -> ValidationResponse:
    puzzle = _decode(body.puzzle)

    options = ValidationOptions(
        min_entry_length=body.min_entry_length,
        require_connected=body.require_connected,
        require_checked=body.require_checked,
        check_symmetry=body.check_symmetry,
        check_duplicates=body.check_duplicates,
        check_incomplete=body.check_incomplete,
        check_missing_clues=body.check_missing_clues,
        check_orphaned_clues=body.check_orphaned_clues,
    )

    report = validate_puzzle(puzzle, options)

    return ValidationResponse(
        valid=report.valid,
        ready=report.ready,
        error_count=len(report.errors),
        warning_count=len(report.warnings),
        issues=[asdict(issue) for issue in report.issues],
    )


@router.post("/puzzles/save", status_code=201)
def save_new_puzzle(
    body: PuzzleRequest,
    repo: Repository,
) -> PuzzleResponse:
    """Persist an entire new puzzle in a single operation."""
    puzzle = _decode(body.puzzle)

    return PuzzleResponse(
        summary=repo.create(puzzle),
        puzzle=_encode(puzzle),
    )
