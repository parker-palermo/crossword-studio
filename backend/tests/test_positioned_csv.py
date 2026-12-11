"""Tests for positioned crossword CSV imports."""

import pytest

from app.core.entries import extract_entries
from app.core.models import Direction, EntryKey
from app.core.positioned_csv import (
    build_positioned,
    loads_positioned,
    parse_positioned,
    tokenize_answer,
)

HEADER = "row,col,direction,answer,clue\n"
DECORATED = HEADER.strip() + ",color,circled\n"


def test_intersection() -> None:
    puzzle = loads_positioned(
        HEADER + "1,1,across,PARIS,City of Light\n" + "1,1,down,PIANO,Instrument\n"
    )

    assert puzzle.grid.rows == 5
    assert puzzle.grid.cols == 5
    assert puzzle.grid.get(0, 0).answer == "P"
    assert puzzle.grid.get(1, 0).answer == "I"
    assert puzzle.grid.get(1, 1).blocked
    assert len(puzzle.clues) == 2

    entries = extract_entries(puzzle)
    assert [entry.pattern for entry in entries] == [
        "PARIS",
        "PIANO",
    ]


def test_metadata_and_dimensions() -> None:
    puzzle = loads_positioned(
        HEADER + "2,2,across,ABC,Clue\n",
        rows=5,
        cols=6,
        title="Example",
        author="Author",
    )

    assert puzzle.title == "Example"
    assert puzzle.author == "Author"
    assert puzzle.grid.rows == 5
    assert puzzle.grid.cols == 6
    assert puzzle.grid.get(0, 0).blocked
    assert puzzle.grid.get(1, 1).answer == "A"


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("abc", ("A", "B", "C")),
        ("[TH]REE", ("TH", "R", "E", "E")),
        ("A[BC]D", ("A", "BC", "D")),
    ],
)
def test_tokenize(
    answer: str,
    expected: tuple[str, ...],
) -> None:
    assert tokenize_answer(answer) == expected


@pytest.mark.parametrize(
    "answer",
    ["", "A", "[ABC]", "A1", "A[]B", "[AB", "A B", "ÉTÉ"],
)
def test_invalid_tokenize(answer: str) -> None:
    with pytest.raises(ValueError):
        tokenize_answer(answer)


def test_rebus_intersection() -> None:
    puzzle = loads_positioned(
        HEADER + "1,1,across,[TH]REE,Number\n" + "1,1,down,[TH]ERE,Location\n"
    )

    assert puzzle.grid.get(0, 0).answer == "TH"
    assert puzzle.grid.rows == 4
    assert puzzle.grid.cols == 4


def test_conflicting_intersection() -> None:
    with pytest.raises(ValueError, match="Conflicting intersection"):
        loads_positioned(HEADER + "1,1,across,PARIS,City\n" + "1,1,down,LONDON,City\n")


def test_decorations() -> None:
    puzzle = loads_positioned(
        DECORATED
        + "1,1,across,CAT,Animal,#ffc0cb,false\n"
        + "1,1,down,CAR,Vehicle,,true\n"
    )

    intersection = puzzle.grid.get(0, 0)

    assert intersection.color == "#FFC0CB"
    assert intersection.circled
    assert not puzzle.grid.get(0, 1).circled
    assert puzzle.grid.get(1, 0).color is None


def test_conflicting_colors() -> None:
    with pytest.raises(ValueError, match="Conflicting colors"):
        loads_positioned(
            DECORATED
            + "1,1,across,CAT,Animal,#FFC0CB,false\n"
            + "1,1,down,CAR,Vehicle,#ADD8E6,false\n"
        )


def test_duplicate_position() -> None:
    with pytest.raises(ValueError, match="Duplicate entry"):
        loads_positioned(
            HEADER + "1,1,across,CAT,Animal\n" + "1,1,across,CAR,Vehicle\n"
        )


def test_duplicate_direct_build() -> None:
    entries = parse_positioned(HEADER + "1,1,across,CAT,Animal\n")

    with pytest.raises(ValueError, match="Duplicate entry"):
        build_positioned(entries + entries)


def test_adjacent_entries_cannot_merge() -> None:
    with pytest.raises(ValueError, match="grid geometry"):
        loads_positioned(HEADER + "1,1,across,CAT,Animal\n" + "1,4,across,DOG,Animal\n")


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "answer,clue\nCAT,Animal",
        HEADER + "0,1,across,CAT,Animal",
        HEADER + "1,0,across,CAT,Animal",
        HEADER + "1,1,diagonal,CAT,Animal",
        HEADER + "one,1,across,CAT,Animal",
        HEADER + "1,1,across,CAT",
        HEADER + '1,1,across,CAT,"unfinished',
        DECORATED + "1,1,across,CAT,Animal,pink,false",
        DECORATED + "1,1,across,CAT,Animal,,maybe",
    ],
)
def test_invalid_csv(payload: str) -> None:
    with pytest.raises(ValueError):
        loads_positioned(payload)


def test_empty_entries() -> None:
    with pytest.raises(ValueError, match="No positioned"):
        loads_positioned(HEADER)


def test_dimensions_too_small() -> None:
    with pytest.raises(ValueError, match="dimensions"):
        loads_positioned(
            HEADER + "1,1,across,CAT,Animal\n",
            cols=2,
        )


def test_dimensions_too_large() -> None:
    with pytest.raises(ValueError, match="dimensions"):
        loads_positioned(HEADER + "100000,1,across,CAT,Animal\n")


def test_quoted_clue_and_bom() -> None:
    puzzle = loads_positioned(
        "\ufeff" + HEADER + '1,1,ACROSS,CAT,"Animal, with whiskers"\n'
    )

    key = EntryKey(0, 0, Direction.ACROSS)

    assert puzzle.clues[key] == "Animal, with whiskers"


def test_multiple_errors() -> None:
    with pytest.raises(
        ValueError,
        match=r"(?s)Line 2:.*Line 3:",
    ):
        parse_positioned(
            HEADER + "0,1,across,CAT,Animal\n" + "1,1,diagonal,DOG,Animal\n"
        )


def test_size_limit() -> None:
    with pytest.raises(ValueError, match="too large"):
        parse_positioned("x" * 2_000_001)


def test_record_limit() -> None:
    with pytest.raises(ValueError, match="Too many"):
        parse_positioned(HEADER + "\n" * 10_001)


def test_blank_rows() -> None:
    entries = parse_positioned(HEADER + "\n1,1,across,CAT,Animal\n")
    assert len(entries) == 1
