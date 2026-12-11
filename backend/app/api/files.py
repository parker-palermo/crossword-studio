"""HTTP endpoints for importing and exporting crossword files."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Response, UploadFile

from app.api.routes import (
    ApiModel,
    PuzzleResponse,
    Repository,
    _encode,
    _not_found,
)
from app.core.answer_csv import AnswerSpec
from app.core.csv_import import import_csv
from app.core.grid_csv import dumps_grid
from app.core.models import Puzzle
from app.core.serialization import dumps_puzzle, loads_puzzle
from app.storage.repository import PuzzleNotFoundError

router = APIRouter(prefix="/api", tags=["Files"])

MAX_UPLOAD_BYTES = 20_000_000


class ImportedPuzzle(PuzzleResponse):
    kind: Literal["puzzle"] = "puzzle"


class ImportedAnswers(ApiModel):
    kind: Literal["answers"] = "answers"
    answers: list[AnswerSpec]


def _read_upload(file: UploadFile) -> str:
    contents = file.file.read(MAX_UPLOAD_BYTES + 1)

    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds maximum size",
        )

    try:
        return contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=422,
            detail="File must use UTF-8 encoding",
        ) from exc


def _save_import(
    puzzle: Puzzle,
    repo: Repository,
) -> ImportedPuzzle:
    return ImportedPuzzle(
        summary=repo.create(puzzle),
        puzzle=_encode(puzzle),
    )


@router.post(
    "/import/csv",
    responses={201: {"description": "Puzzle imported and saved"}},
)
def upload_csv(
    file: UploadFile,
    response: Response,
    repo: Repository,
) -> ImportedPuzzle | ImportedAnswers:
    payload = _read_upload(file)

    try:
        result = import_csv(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    if isinstance(result, Puzzle):
        response.status_code = 201
        return _save_import(result, repo)

    return ImportedAnswers(answers=result)


@router.post("/import/json", status_code=201)
def upload_json(
    file: UploadFile,
    repo: Repository,
) -> ImportedPuzzle:
    payload = _read_upload(file)

    try:
        puzzle = loads_puzzle(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return _save_import(puzzle, repo)


@router.get("/puzzles/{puzzle_id}/export/csv")
def export_csv(
    puzzle_id: str,
    repo: Repository,
) -> Response:
    try:
        saved = repo.get(puzzle_id)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc

    return Response(
        content=dumps_grid(saved.puzzle),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="crossword.csv"'},
    )


@router.get("/puzzles/{puzzle_id}/export/json")
def export_json(
    puzzle_id: str,
    repo: Repository,
) -> Response:
    try:
        saved = repo.get(puzzle_id)
    except PuzzleNotFoundError as exc:
        raise _not_found(puzzle_id) from exc

    return Response(
        content=dumps_puzzle(saved.puzzle),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="crossword.json"'},
    )
