from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, quizzes
from app.core.config import settings

app = FastAPI(title="QuizArena API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(quizzes.router)


@app.get("/health")
def health():
    return {"status": "ok"}
