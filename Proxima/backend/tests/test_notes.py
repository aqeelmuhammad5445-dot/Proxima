"""Notes endpoints (app/routers/notes.py)."""
from datetime import datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from app.routers import notes
from tests.conftest import NOTE_ID, USER_ID

STORED_NOTE = {
    "id": NOTE_ID,
    "user_id": USER_ID,
    "chapter_id": 5,
    "transcript": "transcript text",
    "content": "note text",
    "status": "done",
    "created_at": "2026-11-29T10:00:00+00:00",
}


def upload(client, filename="lecture.txt", content=b"Newton's laws", chapter_id="5"):
    return client.post(
        "/api/notes/upload",
        files={"file": (filename, content, "text/plain")},
        data={"chapter_id": chapter_id},
    )


def allow_upload(fake_db, notes_today=0):
    fake_db.respond("GET", "chapters", [{"id": 5}])
    fake_db.respond("GET", "notes", [{"id": str(i)} for i in range(notes_today)])
    fake_db.respond("POST", "notes", None)
    fake_db.respond("PATCH", "notes", None)


# ---------- POST /api/notes/upload ----------


def test_upload_creates_note_and_processes_it(client, fake_db):
    allow_upload(fake_db)

    response = upload(client, content=b"  Newton's laws \n")

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "processing"
    job_id = body["job_id"]
    UUID(job_id)  # must be a valid UUID

    insert = fake_db.calls_to("POST", "notes")[0]
    assert insert.body["id"] == job_id
    assert insert.body["user_id"] == USER_ID
    assert insert.body["chapter_id"] == 5
    assert insert.body["status"] == "processing"

    # The background task fills in the note (text is stripped).
    update = fake_db.calls_to("PATCH", "notes")[0]
    assert update.params == {"id": f"eq.{job_id}", "user_id": f"eq.{USER_ID}"}
    assert update.body == {"transcript": "Newton's laws", "content": "Newton's laws", "status": "done"}


def test_upload_accepts_md_and_uppercase_extensions(client, fake_db):
    allow_upload(fake_db)
    assert upload(client, filename="notes.md").status_code == 202
    assert upload(client, filename="NOTES.TXT").status_code == 202


def test_upload_rejects_unknown_chapter(client, fake_db):
    fake_db.respond("GET", "chapters", [])
    response = upload(client)
    assert response.status_code == 404
    assert fake_db.calls_to("POST", "notes") == []


def test_daily_limit_blocks_the_eleventh_upload(client, fake_db):
    allow_upload(fake_db, notes_today=10)
    response = upload(client)
    assert response.status_code == 429
    assert fake_db.calls_to("POST", "notes") == []


def test_daily_limit_allows_the_tenth_upload(client, fake_db):
    allow_upload(fake_db, notes_today=9)
    assert upload(client).status_code == 202


def test_daily_limit_counts_from_midnight_pakistan_time(client, fake_db):
    allow_upload(fake_db)
    upload(client)

    count_query = fake_db.calls_to("GET", "notes")[0]
    assert count_query.params["user_id"] == f"eq.{USER_ID}"
    created_at = count_query.params["created_at"]
    assert created_at.startswith("gte.")
    start = datetime.fromisoformat(created_at.removeprefix("gte."))
    assert start.utcoffset() == timedelta(hours=5)
    assert start.time() == time(0, 0)
    assert start.date() == datetime.now(ZoneInfo("Asia/Karachi")).date()


def test_upload_rejects_unsupported_file_type(client, fake_db):
    allow_upload(fake_db)
    response = upload(client, filename="lecture.mp3")
    assert response.status_code == 415
    assert fake_db.calls_to("POST", "notes") == []


def test_upload_rejects_files_over_the_size_limit(client, fake_db, monkeypatch):
    monkeypatch.setattr(notes, "MAX_UPLOAD_BYTES", 10)
    allow_upload(fake_db)
    assert upload(client, content=b"x" * 11).status_code == 413
    assert fake_db.calls_to("POST", "notes") == []
    assert upload(client, content=b"x" * 10).status_code == 202


def test_upload_rejects_non_utf8_text(client, fake_db):
    allow_upload(fake_db)
    response = upload(client, content=b"\xff\xfe\x00bad")
    assert response.status_code == 415
    assert fake_db.calls_to("POST", "notes") == []


def test_failed_processing_marks_note_as_failed(client, fake_db):
    allow_upload(fake_db)
    fake_db.respond("PATCH", "notes", HTTPException(status_code=502, detail="Database request failed."), None)

    response = upload(client)

    assert response.status_code == 202
    patches = fake_db.calls_to("PATCH", "notes")
    assert len(patches) == 2
    assert patches[1].body == {"status": "failed"}
    assert patches[1].params["user_id"] == f"eq.{USER_ID}"


# ---------- GET /api/notes/status/{job_id} ----------


def test_note_status_returns_status_for_owner(client, fake_db):
    fake_db.respond("GET", "notes", [STORED_NOTE])
    response = client.get(f"/api/notes/status/{NOTE_ID}")
    assert response.status_code == 200
    assert response.json() == {"status": "done", "note_id": NOTE_ID}
    query = fake_db.calls[0].params
    assert query["id"] == f"eq.{NOTE_ID}"
    assert query["user_id"] == f"eq.{USER_ID}"


def test_note_status_returns_404_for_someone_elses_note(client, fake_db):
    fake_db.respond("GET", "notes", [])  # filtered out by user_id
    response = client.get(f"/api/notes/status/{NOTE_ID}")
    assert response.status_code == 404


def test_note_status_rejects_invalid_id(client, fake_db):
    response = client.get("/api/notes/status/not-a-uuid")
    assert response.status_code == 422
    assert fake_db.calls == []


# ---------- GET /api/notes/{id} ----------


def test_get_note_returns_contract_fields_only(client, fake_db):
    fake_db.respond("GET", "notes", [STORED_NOTE])
    response = client.get(f"/api/notes/{NOTE_ID}")
    assert response.status_code == 200
    assert response.json() == {
        "id": NOTE_ID,
        "chapter_id": 5,
        "transcript": "transcript text",
        "content": "note text",
        "status": "done",
        "created_at": "2026-11-29T10:00:00+00:00",
    }
    assert fake_db.calls[0].params["user_id"] == f"eq.{USER_ID}"


def test_get_note_returns_404_when_missing(client, fake_db):
    fake_db.respond("GET", "notes", [])
    assert client.get(f"/api/notes/{NOTE_ID}").status_code == 404


# ---------- PUT /api/notes/{id} ----------


def test_put_note_updates_content_for_owner(client, fake_db):
    fake_db.respond("PATCH", "notes", [{**STORED_NOTE, "content": "edited"}])
    response = client.put(f"/api/notes/{NOTE_ID}", json={"content": "edited"})
    assert response.status_code == 200
    assert response.json() == {"id": NOTE_ID, "content": "edited"}
    update = fake_db.calls[0]
    assert update.params == {"id": f"eq.{NOTE_ID}", "user_id": f"eq.{USER_ID}"}
    assert update.body == {"content": "edited"}


def test_put_note_returns_404_for_someone_elses_note(client, fake_db):
    fake_db.respond("PATCH", "notes", [])
    response = client.put(f"/api/notes/{NOTE_ID}", json={"content": "edited"})
    assert response.status_code == 404


def test_put_note_requires_content(client, fake_db):
    response = client.put(f"/api/notes/{NOTE_ID}", json={})
    assert response.status_code == 422
    assert fake_db.calls == []
