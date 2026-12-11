"""Lossless grid CSV interchange and CSV format detection."""

import csv
import io
import json
from enum import StrEnum

from app.core.models import Puzzle
from app.core.serialization import MAX_CELLS, dumps_puzzle, loads_puzzle

FIELDS = (
    "kind",
    "row",
    "col",
    "answer",
    "blocked",
    "color",
    "circled",
    "direction",
    "clue",
    "title",
    "author",
    "rows",
    "cols",
    "version",
)
MAX_CHARS = 20_000_000


class CsvFormat(StrEnum):
    ANSWERS = "answers"
    POSITIONED = "positioned"
    GRID = "grid"


def _reader(payload: str) -> csv.DictReader[str]:
    if len(payload) > MAX_CHARS:
        raise ValueError("CSV is too large")
    return csv.DictReader(
        io.StringIO(payload.removeprefix("\ufeff"), newline=""), strict=True
    )


def detect_csv_format(payload: str) -> CsvFormat:
    try:
        header = [name.strip().lower() for name in _reader(payload).fieldnames or []]
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV header: {exc}") from exc

    fields = set(header)

    if len(fields) != len(header):
        raise ValueError("Duplicate CSV columns")

    if fields == set(FIELDS):
        return CsvFormat.GRID

    positioned_required = {"row", "col", "direction", "answer", "clue"}
    positioned_allowed = positioned_required | {"color", "circled"}

    if positioned_required <= fields <= positioned_allowed:
        return CsvFormat.POSITIONED

    answer_required = {"answer", "clue"}
    answer_allowed = answer_required | {"color", "circled", "theme"}

    if answer_required <= fields <= answer_allowed:
        return CsvFormat.ANSWERS

    raise ValueError("Unrecognized CSV format")


def _bool(value: str) -> bool:
    if value not in ("true", "false"):
        raise ValueError("Expected true or false")
    return value == "true"


def dumps_grid(puzzle: Puzzle) -> str:
    data = json.loads(dumps_puzzle(puzzle))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS)

    writer.writeheader()

    writer.writerow(
        {
            "kind": "meta",
            **{k: data[k] for k in ("title", "author", "rows", "cols", "version")},
        }
    )

    for r, row in enumerate(data["cells"], 1):
        for c, cell in enumerate(row, 1):
            writer.writerow(
                {
                    "kind": "cell",
                    "row": r,
                    "col": c,
                    **cell,
                    "blocked": str(cell["blocked"]).lower(),
                    "circled": str(cell["circled"]).lower(),
                }
            )

    for clue in data["clues"]:
        writer.writerow(
            {
                **clue,
                "kind": "clue",
                "row": clue["row"] + 1,
                "col": clue["col"] + 1,
            }
        )

    return stream.getvalue()


def loads_grid(payload: str) -> Puzzle:
    if detect_csv_format(payload) != CsvFormat.GRID:
        raise ValueError("Expected complete-grid CSV")

    reader = _reader(payload)
    reader.fieldnames = [name.strip().lower() for name in reader.fieldnames or []]

    data: dict[str, object] = {}
    cells: dict[tuple[int, int], dict[str, object]] = {}
    clues: list[dict[str, object]] = []

    allowed = {
        "meta": {"title", "author", "rows", "cols", "version"},
        "cell": {"row", "col", "answer", "blocked", "color", "circled"},
        "clue": {"row", "col", "direction", "clue"},
    }

    try:
        for record in reader:
            if None in record or any(v is None for v in record.values()):
                raise ValueError("Incorrect number of columns")

            kind = record["kind"]

            if kind not in allowed:
                raise ValueError("Unknown record kind")

            unused = set(FIELDS) - allowed[kind] - {"kind"}

            if any(record[k] for k in unused):
                raise ValueError("Unexpected field for record kind")

            if kind == "meta":
                if data:
                    raise ValueError("Duplicate metadata")

                data = {k: record[k] for k in ("title", "author")}
                data.update({k: int(record[k]) for k in ("rows", "cols", "version")})
                continue

            r = int(record["row"]) - 1
            c = int(record["col"]) - 1

            if r < 0 or c < 0:
                raise ValueError("Coordinates must be positive")

            if kind == "cell":
                if (r, c) in cells:
                    raise ValueError("Duplicate cell")

                cells[r, c] = {
                    "answer": record["answer"],
                    "color": record["color"] or None,
                    "blocked": _bool(record["blocked"]),
                    "circled": _bool(record["circled"]),
                }
            else:
                clues.append(
                    {
                        "row": r,
                        "col": c,
                        "direction": record["direction"],
                        "clue": record["clue"],
                    }
                )

    except (csv.Error, ValueError) as exc:
        raise ValueError(f"Line {reader.line_num}: {exc}") from exc

    if not data:
        raise ValueError("Missing metadata")

    rows, cols = data["rows"], data["cols"]

    assert isinstance(rows, int) and isinstance(cols, int)

    if rows < 1 or cols < 1 or rows * cols > MAX_CELLS:
        raise ValueError("Invalid grid dimensions")

    if len(cells) != rows * cols or any(r >= rows or c >= cols for r, c in cells):
        raise ValueError("Missing or out-of-bounds cells")

    data["cells"] = [[cells[r, c] for c in range(cols)] for r in range(rows)]
    data["clues"] = clues

    return loads_puzzle(json.dumps(data))
