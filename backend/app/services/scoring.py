"""Logique métier pure : score pondéré et contrôle du chrono côté serveur."""

from datetime import datetime, timedelta
from decimal import Decimal


def compute_score(
    answers: list[bool | None],
    points_correct: Decimal,
    points_wrong: Decimal,
) -> Decimal:
    """True = bonne réponse, False = mauvaise, None = sans réponse (0 pt).

    `points_wrong` est la valeur absolue de la pénalité (ex. Decimal("0.5")).
    """
    score = Decimal("0")
    for answer in answers:
        if answer is True:
            score += points_correct
        elif answer is False:
            score -= points_wrong
    return score


def is_within_deadline(
    now: datetime, deadline_at: datetime, margin_seconds: int
) -> bool:
    return now <= deadline_at + timedelta(seconds=margin_seconds)
