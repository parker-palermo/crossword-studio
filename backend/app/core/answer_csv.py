"""Import and export answer lists for crossword construction."""

import csv
import io
from dataclasses import dataclass

MAX_ROWS = 10_000
MAX_CHARS = 2_000_000
REQUIRED = {"answer", "clue"}
FIELDS = ("answer", "clue", "color", "circled", "theme")


@dataclass(frozen=True, slots=True)
class AnswerSpec:
    answer: str
    clue: str
    color: str | None = None
    circled: bool = False
    theme: bool = False


def _boolean(value: str) -> bool:
    value = value.strip().lower()

    if value in ("", "false", "0"):
        return False

    if value in ("true", "1"):
        return True

    raise ValueError("Expected true or false")


def _parse(row: dict[str, str]) -> AnswerSpec:
    answer = "".join(c for c in row["answer"] if not (c.isspace() or c in "-'’"))

    if not answer or not answer.isascii() or not answer.isalpha():
        raise ValueError("Answer must contain ASCII letters")

    color = row.get("color", "").strip() or None

    if color is not None and (
        len(color) != 7
        or color[0] != "#"
        or any(c not in "0123456789abcdefABCDEF" for c in color[1:])
    ):
        raise ValueError("Color must be #RRGGBB")

    return AnswerSpec(
        answer.upper(),
        row["clue"],
        color,
        _boolean(row.get("circled", "")),
        _boolean(row.get("theme", "")),
    )


def loads_answers(payload: str) -> list[AnswerSpec]:
    if len(payload) > MAX_CHARS:
        raise ValueError("CSV is too large")

    reader = csv.reader(
        io.StringIO(payload.removeprefix("\ufeff"), newline=""),
        strict=True,
    )

    result: list[AnswerSpec] = []
    seen: set[str] = set()
    errors: list[str] = []

    try:
        header = [field.strip().lower() for field in next(reader, [])]

        if not REQUIRED.issubset(header) or len(header) != len(set(header)):
            raise ValueError("CSV requires unique answer and clue columns")

        if set(header).difference(FIELDS):
            raise ValueError("Unknown CSV columns")

        for index, values in enumerate(reader, start=1):
            if index > MAX_ROWS:
                raise ValueError("Too many CSV records")

            if not values or all(not value.strip() for value in values):
                continue

            try:
                if len(values) != len(header):
                    raise ValueError("Incorrect number of columns")

                spec = _parse(dict(zip(header, values, strict=True)))

                if spec.answer in seen:
                    raise ValueError(f"Duplicate answer {spec.answer}")

                seen.add(spec.answer)
                result.append(spec)

            except ValueError as exc:
                errors.append(f"Line {reader.line_num}: {exc}")

    except csv.Error as exc:
        raise ValueError(f"Line {reader.line_num}: {exc}") from exc

    if errors:
        raise ValueError("\n".join(errors))

    return result


def dumps_answers(answers: list[AnswerSpec]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)

    writer.writerow(FIELDS)

    for spec in answers:
        writer.writerow(
            (
                spec.answer,
                spec.clue,
                spec.color or "",
                str(spec.circled).lower(),
                str(spec.theme).lower(),
            )
        )

    return stream.getvalue()
