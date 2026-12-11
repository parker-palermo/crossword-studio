"""Tests for answer-list CSV import and export."""

import pytest

from app.core.answer_csv import AnswerSpec, dumps_answers, loads_answers


def test_round_trip() -> None:
    specs = [
        AnswerSpec(
            "PARIS",
            'Ville, "lumière"\nFrance',
            "#FFC0CB",
            True,
            True,
        )
    ]

    assert loads_answers(dumps_answers(specs)) == specs


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("Barr Hill", "BARRHILL"),
        ("O’Connor", "OCONNOR"),
        ("mother-in-law", "MOTHERINLAW"),
    ],
)
def test_normalize(answer: str, expected: str) -> None:
    result = loads_answers(f"answer,clue\n{answer},Clue\n")
    assert result[0].answer == expected


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "answer\nA",
        "answer,clue,answer\nA,B,C",
        "answer,clue,other\nA,B,C",
        "answer,clue\nA",
        "answer,clue\nA,B,C",
        'answer,clue\nA,"unclosed',
        "answer,clue\n123,A",
        "answer,clue\nÉ,A",
        "answer,clue\n,A",
        "answer,clue,color\nA,B,pink",
        "answer,clue,theme\nA,B,maybe",
        "answer,clue\nA,B\na,C",
    ],
)
def test_invalid(payload: str) -> None:
    with pytest.raises(ValueError):
        loads_answers(payload)


def test_bom_and_blanks() -> None:
    assert loads_answers("\ufeff ANSWER , CLUE\r\n\r\nABC,\r\n") == [
        AnswerSpec("ABC", "")
    ]


def test_empty() -> None:
    assert loads_answers(dumps_answers([])) == []


def test_multiple_errors() -> None:
    with pytest.raises(ValueError, match=r"(?s)Line 2:.*Line 3:"):
        loads_answers("answer,clue\n1,A\n2,B\n")


def test_limits() -> None:
    with pytest.raises(ValueError, match="too large"):
        loads_answers("a" * 2_000_001)

    with pytest.raises(ValueError, match="Too many"):
        loads_answers("answer,clue\n" + "\n" * 10_001)
