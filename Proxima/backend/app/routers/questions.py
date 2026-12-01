from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user
from app.models import AttemptSubmission
from app.supabase import supabase_request

router = APIRouter(prefix="/api")


@router.get("/questions")
async def get_questions(chapter_id: int) -> list[dict[str, Any]]:
    rows = await supabase_request(
        "GET",
        "questions",
        params={
            "select": "id,type,text,options",
            "chapter_id": f"eq.{chapter_id}",
            "order": "id",
        },
    )
    return rows


@router.post("/attempts")
async def create_attempt(
    submission: AttemptSubmission,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    questions = await supabase_request(
        "GET",
        "questions",
        params={
            "select": "id,answer,explanation",
            "id": f"eq.{submission.question_id}",
            "limit": "1",
        },
    )
    if not questions:
        raise HTTPException(status_code=404, detail="Question not found.")
    question = questions[0]
    correct_answer = question["answer"]
    is_correct = submission.selected_answer == correct_answer
    await supabase_request(
        "POST",
        "attempts",
        body={
            "user_id": user["id"],
            "question_id": submission.question_id,
            "is_correct": is_correct,
        },
        prefer="return=minimal",
    )
    return {
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "explanation": question["explanation"],
    }


@router.get("/flashcards")
async def get_flashcards(chapter_id: int) -> list[dict[str, Any]]:
    return await supabase_request(
        "GET",
        "flashcards",
        params={
            "select": "id,front,back",
            "chapter_id": f"eq.{chapter_id}",
            "order": "id",
        },
    )
