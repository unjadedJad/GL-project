from datetime import datetime, timedelta
from decimal import Decimal

from app.services.scoring import compute_score, is_within_deadline

PLUS = Decimal("2")
MINUS = Decimal("0.5")


def test_all_correct():
    assert compute_score([True, True, True], PLUS, MINUS) == Decimal("6")


def test_wrong_answers_are_penalised():
    assert compute_score([True, False], PLUS, MINUS) == Decimal("1.5")


def test_unanswered_scores_zero():
    assert compute_score([None, None, True], PLUS, MINUS) == Decimal("2")


def test_decimal_precision_is_exact():
    assert compute_score([False] * 3, PLUS, Decimal("0.1")) == Decimal("-0.3")


def test_submission_within_margin_is_accepted():
    deadline = datetime(2026, 1, 1, 12, 0, 0)
    assert is_within_deadline(deadline + timedelta(seconds=3), deadline, 5)


def test_submission_after_margin_is_rejected():
    deadline = datetime(2026, 1, 1, 12, 0, 0)
    assert not is_within_deadline(deadline + timedelta(seconds=6), deadline, 5)
