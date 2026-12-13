from decimal import Decimal

from app.core.security import hash_password
from app.models import Quiz, Role, User


def _make_user(db, email="eleve@test.dz", password="secret123", role=Role.STUDENT):
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name="Test",
        role=role,
    )
    db.add(user)
    db.commit()
    return user


def _login(client, email="eleve@test.dz", password="secret123"):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_login_success_returns_token(client, db_session):
    _make_user(db_session)
    response = _login(client)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_returns_401(client, db_session):
    _make_user(db_session)
    assert _login(client, password="faux").status_code == 401


def test_quizzes_require_authentication(client):
    assert client.get("/quizzes").status_code == 401


def test_quizzes_lists_only_published(client, db_session):
    teacher = _make_user(db_session, "prof@test.dz", role=Role.TEACHER)
    for title, published in (("Publié", True), ("Brouillon", False)):
        db_session.add(
            Quiz(
                owner_id=teacher.id,
                title=title,
                description="",
                duration_max_seconds=600,
                points_correct=Decimal("2"),
                points_wrong=Decimal("0.5"),
                is_published=published,
            )
        )
    db_session.commit()
    _make_user(db_session)
    token = _login(client).json()["access_token"]

    response = client.get("/quizzes", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert [q["title"] for q in response.json()] == ["Publié"]
