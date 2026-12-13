"""Peuple la base avec un jeu de données de démonstration.

Usage (depuis backend/, après `alembic upgrade head`) : python -m scripts.seed
Idempotent : ne fait rien si des utilisateurs existent déjà.
"""

import hashlib
import random
import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

import app.models  # noqa: F401
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Attempt,
    AttemptQuestion,
    AttemptStatus,
    Choice,
    Difficulty,
    DrawRule,
    Question,
    QuestionSource,
    Quiz,
    Role,
    User,
)
from app.services.scoring import compute_score

TEACHER_PASSWORD = "Teacher@2026"
STUDENT_PASSWORD = "Student@2026"

USERS = [
    ("teacher@quizarena.dz", "Karim Benali (Enseignant)", Role.TEACHER),
    ("student1@quizarena.dz", "Amel Haddad (Étudiante)", Role.STUDENT),
    ("student2@quizarena.dz", "Yanis Cherif (Étudiant)", Role.STUDENT),
    ("student3@quizarena.dz", "Lina Messaoud (Étudiante)", Role.STUDENT),
]

E, M, H = Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD

# (énoncé, difficulté, bonne réponse, mauvaises réponses)
QUESTIONS = [
    (
        "Quel mot-clé définit une fonction en Python ?",
        E,
        "def",
        ["function", "func", "define"],
    ),
    (
        "Quelle structure Python est ordonnée et modifiable ?",
        E,
        "list",
        ["tuple", "set", "frozenset"],
    ),
    ("Que renvoie len('abc') ?", E, "3", ["2", "4", "'abc'"]),
    ("Quel symbole commence un commentaire en Python ?", E, "#", ["//", "--", "/*"]),
    (
        "Quel type est le résultat de 3 / 2 en Python 3 ?",
        E,
        "float",
        ["int", "str", "bool"],
    ),
    ("Quel code HTTP signifie « Conflit » ?", M, "409", ["401", "404", "422"]),
    ("Quel code HTTP signifie « Non authentifié » ?", M, "401", ["403", "404", "500"]),
    (
        "Quelle commande Git crée une branche et s'y place ?",
        M,
        "git checkout -b nom",
        ["git branch -d nom", "git merge nom", "git stash"],
    ),
    (
        "En SQL, quelle clause filtre les groupes après un GROUP BY ?",
        M,
        "HAVING",
        ["WHERE", "ORDER BY", "LIMIT"],
    ),
    (
        "Quel niveau d'isolation SQL empêche les lectures non répétables ?",
        H,
        "REPEATABLE READ",
        ["READ UNCOMMITTED", "READ COMMITTED", "Aucun"],
    ),
    (
        "Quelle clause PostgreSQL verrouille les lignes sélectionnées ?",
        H,
        "FOR UPDATE",
        ["WITH (NOLOCK)", "SET LOCK", "READ ONLY"],
    ),
    (
        "Quelle est la complexité d'une recherche dans un index B-tree ?",
        H,
        "O(log n)",
        ["O(1)", "O(n)", "O(n log n)"],
    ),
]

DRAW = {E: 2, M: 2, H: 1}


def content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    return hashlib.sha256(normalized.encode()).hexdigest()


def main() -> None:
    rng = random.Random(2026)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)) is not None:
            print("Base déjà peuplée : seed ignoré.")
            return

        users = {}
        for email, name, role in USERS:
            password = TEACHER_PASSWORD if role is Role.TEACHER else STUDENT_PASSWORD
            user = User(
                email=email,
                password_hash=hash_password(password),
                full_name=name,
                role=role,
            )
            db.add(user)
            users[email] = user
        db.flush()

        quiz = Quiz(
            owner_id=users["teacher@quizarena.dz"].id,
            title="Culture technique : Python, HTTP, Git et SQL",
            description="Quiz de démonstration : 5 questions tirées au hasard.",
            duration_max_seconds=600,
            network_margin_seconds=5,
            points_correct=Decimal("2"),
            points_wrong=Decimal("0.5"),
            is_published=True,
        )
        db.add(quiz)
        db.flush()

        for difficulty, count in DRAW.items():
            db.add(
                DrawRule(quiz_id=quiz.id, difficulty=difficulty, question_count=count)
            )

        questions = []
        for text, difficulty, good, bad in QUESTIONS:
            question = Question(
                quiz_id=quiz.id,
                text=text,
                difficulty=difficulty,
                source=QuestionSource.MANUAL,
                content_hash=content_hash(text),
            )
            labels = [(good, True)] + [(label, False) for label in bad]
            rng.shuffle(labels)
            question.choices = [
                Choice(label=label, is_correct=ok, position=i)
                for i, (label, ok) in enumerate(labels, start=1)
            ]
            db.add(question)
            questions.append(question)
        db.flush()

        # Tentatives terminées (alimentent le classement)
        now = datetime.now(UTC)
        skills = {"student1@quizarena.dz": 0.9, "student2@quizarena.dz": 0.6}
        for email, skill in skills.items():
            drawn = []
            for difficulty, count in DRAW.items():
                pool = [q for q in questions if q.difficulty is difficulty]
                drawn += rng.sample(pool, count)
            started = now - timedelta(hours=2)
            attempt = Attempt(
                quiz_id=quiz.id,
                student_id=users[email].id,
                status=AttemptStatus.SUBMITTED,
                started_at=started,
                deadline_at=started + timedelta(seconds=quiz.duration_max_seconds),
                submitted_at=started + timedelta(minutes=7),
                max_score=quiz.points_correct * len(drawn),
            )
            answers = []
            for position, question in enumerate(drawn, start=1):
                correct = rng.random() < skill
                choice = next(c for c in question.choices if c.is_correct == correct)
                answers.append(correct)
                attempt.items.append(
                    AttemptQuestion(
                        question_id=question.id,
                        position=position,
                        selected_choice_id=choice.id,
                        is_correct=correct,
                        points_awarded=(
                            quiz.points_correct if correct else -quiz.points_wrong
                        ),
                    )
                )
            attempt.score = compute_score(
                answers, quiz.points_correct, quiz.points_wrong
            )
            db.add(attempt)

        db.commit()
        print("Seed terminé : 1 enseignant, 3 étudiants, 1 quiz, 12 questions.")
        print(f"  Enseignant : teacher@quizarena.dz / {TEACHER_PASSWORD}")
        print(f"  Étudiant   : student1@quizarena.dz / {STUDENT_PASSWORD}")


if __name__ == "__main__":
    main()
