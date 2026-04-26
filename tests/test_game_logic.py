"""
Tests for logic_utils — the pure game logic module.

All functions are tested in isolation with no Streamlit dependency,
making these fast and reliable unit tests.
"""
import pytest
from logic_utils import check_guess, get_range_for_difficulty, parse_guess, update_score


# ---------------------------------------------------------------------------
# check_guess
# ---------------------------------------------------------------------------

def test_winning_guess():
    assert check_guess(50, 50) == "Win"


def test_guess_too_high():
    assert check_guess(60, 50) == "Too High"


def test_guess_too_low():
    assert check_guess(40, 50) == "Too Low"


def test_guess_boundary_too_high():
    assert check_guess(51, 50) == "Too High"


def test_guess_boundary_too_low():
    assert check_guess(49, 50) == "Too Low"


# ---------------------------------------------------------------------------
# get_range_for_difficulty
# ---------------------------------------------------------------------------

def test_range_easy():
    assert get_range_for_difficulty("Easy") == (1, 20)


def test_range_normal():
    assert get_range_for_difficulty("Normal") == (1, 100)


def test_range_hard():
    assert get_range_for_difficulty("Hard") == (1, 50)


def test_range_unknown_defaults_to_normal():
    assert get_range_for_difficulty("Unknown") == (1, 100)


# ---------------------------------------------------------------------------
# parse_guess
# ---------------------------------------------------------------------------

def test_parse_valid_integer():
    ok, val, err = parse_guess("42")
    assert ok is True
    assert val == 42
    assert err is None


def test_parse_float_truncates():
    ok, val, err = parse_guess("7.9")
    assert ok is True
    assert val == 7


def test_parse_empty_string():
    ok, val, err = parse_guess("")
    assert ok is False
    assert val is None
    assert err is not None


def test_parse_none():
    ok, val, err = parse_guess(None)
    assert ok is False


def test_parse_non_number():
    ok, val, err = parse_guess("abc")
    assert ok is False
    assert "not a number" in err.lower()


# ---------------------------------------------------------------------------
# update_score
# ---------------------------------------------------------------------------

def test_score_win_first_attempt():
    # attempt_number=1: points = 100 - 10*(1+1) = 80
    result = update_score(0, "Win", 1)
    assert result == 80


def test_score_win_minimum_points():
    # attempt_number=10: 100 - 10*11 = -10 → clamped to 10
    result = update_score(0, "Win", 10)
    assert result == 10


def test_score_too_high_even_attempt():
    # Even attempt_number adds 5
    result = update_score(100, "Too High", 2)
    assert result == 105


def test_score_too_high_odd_attempt():
    # Odd attempt_number subtracts 5
    result = update_score(100, "Too High", 3)
    assert result == 95


def test_score_too_low():
    result = update_score(100, "Too Low", 1)
    assert result == 95


def test_score_unknown_outcome():
    result = update_score(100, "Unexpected", 1)
    assert result == 100
