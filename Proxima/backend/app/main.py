from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN
from app.routers import navigation, notes, questions

app = FastAPI(title="Brightpath API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(navigation.router)
app.include_router(notes.router)
app.include_router(questions.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
