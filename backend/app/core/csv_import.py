"""Unified CSV import interface."""

from app.core.answer_csv import AnswerSpec, loads_answers
from app.core.grid_csv import CsvFormat, detect_csv_format, loads_grid
from app.core.models import Puzzle
from app.core.positioned_csv import loads_positioned


def import_csv(payload: str) -> Puzzle | list[AnswerSpec]:
    """Detect the CSV format and import its contents."""
    kind = detect_csv_format(payload)

    if kind == CsvFormat.ANSWERS:
        return loads_answers(payload)

    if kind == CsvFormat.POSITIONED:
        return loads_positioned(payload)

    return loads_grid(payload)
