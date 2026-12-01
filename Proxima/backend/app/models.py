from typing import Any

from pydantic import BaseModel, Field


class ProfileSelection(BaseModel):
    board_id: int
    class_id: int
    group_id: int | None = None


class NoteContent(BaseModel):
    content: str


class AttemptSubmission(BaseModel):
    question_id: int
    selected_answer: Any = Field(...)
