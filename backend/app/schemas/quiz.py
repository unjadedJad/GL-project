import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class QuizOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    duration_max_seconds: int
    points_correct: Decimal
    points_wrong: Decimal
