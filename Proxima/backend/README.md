# Brightpath FastAPI backend

Supabase Postgres is the only database. The schema source of truth is `../supabase/schema.sql`; `../supabase/seed.sql` inserts the BIEK launch curriculum.

## Setup

1. Create a Supabase project.
2. Run `supabase/schema.sql`, then `supabase/seed.sql` in the Supabase SQL Editor.
3. Copy `.env.example` to `.env` and fill in the Supabase URL, anon key, and service-role key. Keep `.env` private.
4. Install dependencies and run the API:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## API

The routes follow `PROJECT_NOTES.md`. Authenticated routes require a Supabase access token in `Authorization: Bearer <token>`. The backend verifies the token with Supabase Auth and gets `user_id` from the verified user. It never trusts a user ID from the request body.

The service-role key is used only by FastAPI. Queries for profiles, notes, and attempts are always scoped to the verified user. `/api/questions` omits answers; FastAPI returns the correct answer and explanation only after a submitted attempt.

The current note-processing step accepts `.txt` and `.md` files and stores their text. Audio/video transcription is intentionally not enabled until a speech-to-text provider and background-job approach are chosen.
