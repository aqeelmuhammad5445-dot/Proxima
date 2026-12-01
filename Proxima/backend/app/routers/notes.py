from datetime import datetime, time
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

from app.auth import get_current_user
from app.config import DAILY_UPLOAD_LIMIT, MAX_UPLOAD_BYTES
from app.models import NoteContent
from app.supabase import supabase_request

router = APIRouter(prefix="/api/notes")


async def process_text_note(note_id: str, user_id: str, text: str) -> None:
    try:
        await supabase_request(
            "PATCH",
            "notes",
            params={"id": f"eq.{note_id}", "user_id": f"eq.{user_id}"},
            body={"transcript": text, "content": text, "status": "done"},
            prefer="return=minimal",
        )
    except Exception:
        await supabase_request(
            "PATCH",
            "notes",
            params={"id": f"eq.{note_id}", "user_id": f"eq.{user_id}"},
            body={"status": "failed"},
            prefer="return=minimal",
        )


async def get_owned_note(note_id: str, user_id: str) -> dict[str, Any]:
    rows = await supabase_request(
        "GET",
        "notes",
        params={
            "select": "id,user_id,chapter_id,transcript,content,status,created_at",
            "id": f"eq.{note_id}",
            "user_id": f"eq.{user_id}",
            "limit": "1",
        },
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Note not found.")
    return rows[0]


@router.post("/upload", status_code=202)
async def upload_note(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    chapter_id: int = Form(...),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    chapter = await supabase_request(
        "GET", "chapters", params={"select": "id", "id": f"eq.{chapter_id}", "limit": "1"}
    )
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found.")

    start_of_day = datetime.combine(
        datetime.now(ZoneInfo("Asia/Karachi")).date(),
        time.min,
        tzinfo=ZoneInfo("Asia/Karachi"),
    ).isoformat()
    todays_notes = await supabase_request(
        "GET",
        "notes",
        params={
            "select": "id",
            "user_id": f"eq.{user['id']}",
            "created_at": f"gte.{start_of_day}",
        },
    )
    if len(todays_notes) >= DAILY_UPLOAD_LIMIT:
        raise HTTPException(status_code=429, detail="Daily note upload limit reached.")

    if not file.filename or not file.filename.lower().endswith((".txt", ".md")):
        raise HTTPException(status_code=415, detail="This setup currently accepts .txt and .md files.")
    file_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Upload is larger than 5 MB.")
    try:
        text = file_bytes.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=415, detail="The note file must be UTF-8 text.") from exc

    note_id = str(uuid4())
    await supabase_request(
        "POST",
        "notes",
        body={
            "id": note_id,
            "user_id": user["id"],
            "chapter_id": chapter_id,
            "transcript": "",
            "content": "",
            "status": "processing",
        },
        prefer="return=minimal",
    )
    background_tasks.add_task(process_text_note, note_id, user["id"], text)
    return {"job_id": note_id, "status": "processing"}


@router.get("/status/{job_id}")
async def get_note_status(job_id: UUID, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    note = await get_owned_note(str(job_id), user["id"])
    return {"status": note["status"], "note_id": note["id"]}


@router.get("/{note_id}")
async def get_note(note_id: UUID, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    note = await get_owned_note(str(note_id), user["id"])
    return {key: note[key] for key in ("id", "chapter_id", "transcript", "content", "status", "created_at")}


@router.put("/{note_id}")
async def put_note(
    note_id: UUID,
    update: NoteContent,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    rows = await supabase_request(
        "PATCH",
        "notes",
        params={"id": f"eq.{note_id}", "user_id": f"eq.{user['id']}"},
        body={"content": update.content},
        prefer="return=representation",
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Note not found.")
    return {"id": rows[0]["id"], "content": rows[0]["content"]}
