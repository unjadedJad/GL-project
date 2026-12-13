from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Quiz, User
from app.schemas.quiz import QuizOut

router = APIRouter(prefix="/quizzes", tags=["quizzes"])


@router.get("", response_model=list[QuizOut])
def list_published_quizzes(
    db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    """Quiz publiés (le corrigé n'est jamais exposé ici)."""
    return db.scalars(
        select(Quiz).where(Quiz.is_published.is_(True)).order_by(Quiz.created_at)
    ).all()
