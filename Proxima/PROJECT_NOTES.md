# PROJECT_NOTES.md

> Upload this file with EVERY request to ANY AI (Claude, ChatGPT/Codex, DeepSeek).
> Keep it updated. If this file and the code disagree, tell me before changing anything.
> Last updated: 2026-11-29

---

## 1. Project summary

An education website for school students in Pakistan.

- **Launch scope:** BIEK (Board of Intermediate Education Karachi) -> First Year / Part I (11th) -> Computer Science (under the General Science stream)
- **Launch subjects:**
  - Compulsory: English, Urdu, Islamiat
  - Elective: Math, Physics, Computer
- **Later:** more boards, classes, groups, Urdu support, O/A Levels, entry tests
- **Users:** students (free accounts). Each student picks Board, Class, and Group (if their class has groups) once, and the site shows only their subjects.

> Board row in `boards`: "BIEK". Class row in `classes`: "First Year (Part I)".
> Group row in `groups`: "Computer Science" (it belongs to the General Science stream, see Groups below).

### Groups

Groups are the study streams students choose. Use these names exactly:

| Group | Typical subjects (verify against the official syllabus of your board) |
|-------|-----------------------------------------------------------------------|
| General Science | Stream that contains Computer Science (below). Other combinations: [FILL IN from BIEK syllabus if needed] |
| Computer Science (under General Science) | Compulsory: English, Urdu, Islamiat. Elective: Math, Physics, Computer (verified by owner for BIEK Part I) |
| Pre-Engineering | Physics, Chemistry, Math (typical, not verified for BIEK) |
| Pre-Medical | Physics, Chemistry, Biology |
| Commerce | Principles of Accounting, Principles of Commerce, Economics, Business Math (names vary by board) |

- Compulsory subjects (English, Urdu, Islamiat, Pakistan Studies) are shared by all groups. Store them once and link them to every group.
- Groups mostly apply from 9th to 12th class. Lower classes have no group (group_id is empty).
- Subject lists and group names differ between boards and classes. Fill in the real ones from your board's syllabus.
- More groups can be added later as data (e.g. Arts/Humanities) with no code changes.

## 2. Features (build in this order)

| # | Feature | Status |
|---|---------|--------|
| 1 | Accounts + Board/Class/Group/Subject/Chapter navigation (student picks group once, sees only their subjects) | in progress |
| 2 | Audio/video upload -> transcript -> notes (handwriting-style, PDF export) | not started |
| 3 | Flashcards (generated from notes, spaced repetition) | not started |
| 4 | Question bank by class/topic + attempts and scores | not started |
| 5 | AI chatbot for doubts (answers from our own content first) | not started |
| 6 | Past papers + uploaded video library | not started |
| 7 | Topic -> generated video | not started |

Status values: not started / in progress / done / broken

## 3. Who builds what

- **Backend + Database:** Claude
- **Frontend:** ChatGPT
- **Reasoning, planning, code review:** DeepSeek
- Whoever edits the database schema must receive this file first. There is ONE schema file: `supabase/schema.sql` (PostgreSQL for Supabase). No SQLite copies.

## 4. Tech stack

- **Frontend:** Next.js, React, Tailwind CSS
- **Backend:** FastAPI (Python)
- **Database, auth, file storage:** Supabase (PostgreSQL)
- **AI (inside the site):** Claude API
- **Speech-to-text:** [Whisper / AssemblyAI / Deepgram] (decide before Feature 2)
- **Background jobs:** [Inngest / BullMQ / FastAPI background tasks] (decide before Feature 2)
- **Hosting:** Vercel (frontend), [Railway / Render] (backend and heavy jobs)

## 5. Folder structure

```
/frontend            -> Next.js app
  /app               -> pages
  /components        -> reusable UI pieces
  /lib               -> helpers (api client, supabase client with anon key only)
  .env.local         -> frontend env (NEVER commit)
/backend             -> FastAPI app
  /app
    main.py          -> app start, CORS setup
    /routers         -> one file per area (navigation, notes, questions, ...)
    /services        -> business logic
  /tests             -> unit tests (pytest, fake database, no real keys)
  pytest.ini         -> test settings
  requirements-dev.txt -> requirements.txt + test tools
  requirements.txt
  .env               -> backend secrets (NEVER commit)
/supabase
  schema.sql         -> database tables (single source of truth)
  seed.sql           -> BIEK launch board, class, group, and subjects
PROJECT_NOTES.md
.gitignore           -> must include .env and .env.local
```

## 6. Database tables

> Source of truth: /supabase/schema.sql. Use these exact names.

```
boards          (id, name)
classes         (id, board_id, name)
groups          (id, name)                          -- Computer Science, General Science, Pre-Engineering, Pre-Medical, Commerce
subjects        (id, class_id, name)
group_subjects  (id, group_id, subject_id, is_compulsory)
                                                    -- UNIQUE(group_id, subject_id)
                                                    -- links subjects to groups; a subject like English can link to ALL groups
user_profiles   (user_id, board_id, class_id, group_id)
                                                    -- user_id = Supabase Auth user id
                                                    -- group_id can be empty for classes without groups
chapters        (id, subject_id, number, title)
topics          (id, chapter_id, number, section, title, position)
                                                    -- UNIQUE(chapter_id, number); number is text like '1.4'; order by position
questions       (id, chapter_id, type, text, options, answer, explanation, source, year)
                                                    -- type is one of: mcq, short, long
flashcards      (id, chapter_id, front, back)
notes           (id, user_id, chapter_id, transcript, content, status, created_at)
                                                    -- id is a UUID (string)
                                                    -- status is one of: processing, done, failed
past_papers     (id, subject_id, year, file_url, source_link)
videos          (id, chapter_id, title, url)
attempts        (id, user_id, question_id, is_correct, created_at)
                                                    -- written by the backend only
```

Users are handled by Supabase Auth. There is NO separate `users` table: student data lives in `user_profiles`.

## 7. API contract

> Backend (Claude) defines it. Frontend (ChatGPT) must follow it exactly.
> If an endpoint changes, update THIS section first, then tell the other AI.

**Auth:** Endpoints marked (auth) need the header `Authorization: Bearer <Supabase access token>`. The backend verifies the token and takes the user id from it, never from the request body.

### Navigation (boards, classes, groups, subjects, chapters)

```
GET /api/boards
  Response: [ { id, name } ]

GET /api/classes?board_id=1
  Response: [ { id, board_id, name } ]

GET /api/groups?class_id=3
  Response: [ { id, name } ]            -- empty list if the class has no groups

GET /api/subjects?class_id=3&group_id=2
  Response: [ { id, name, is_compulsory } ]
  Note: group_id is optional. Without it, return all subjects of the class.

GET /api/chapters?subject_id=7
  Response: [ { id, number, title } ]

GET /api/topics?chapter_id=5
  Response: [ { id, number, section, title } ]
  Note: topics are ordered by position; returns an empty list when the chapter has no topics.

PUT /api/profile   (auth)
  Request:  { board_id, class_id, group_id? }
  Response: { board_id, class_id, group_id }

GET /api/profile   (auth)
  Response: { board_id, class_id, group_id }
```

### Notes

```
POST /api/notes/upload   (auth)
  Request:  multipart form { file, chapter_id }
  Response: { job_id, status: "processing" }
  Note: job_id is the id of the new row in `notes`.

GET /api/notes/status/:job_id   (auth)
  Response: { status: "processing" | "done" | "failed", note_id?: string }

GET /api/notes/:id   (auth)
  Response: { id, chapter_id, transcript, content, status, created_at }

PUT /api/notes/:id   (auth)
  Request:  { content }
  Response: { id, content }
```

### Questions

```
GET /api/questions?chapter_id=5
  Response: [ { id, type, text, options } ]
  Note: the answer and explanation are NOT sent here.

POST /api/attempts   (auth)
  Request:  { question_id, selected_answer }
  Response: { is_correct, correct_answer, explanation }
```

### Flashcards

```
GET /api/flashcards?chapter_id=5
  Response: [ { id, front, back } ]
```

> Add new endpoints below as features are built.

## 8. Rules for any AI working on this project

1. Read this file and all uploaded code BEFORE writing anything.
2. Before coding, list the endpoints, table fields, and function names you will use, exactly as written here or in the code.
3. Do NOT invent names that are not in these files. If something is missing, ask me.
4. Change only what I asked for. Do not rewrite unrelated files.
5. At the end, list every file you changed and every new name you added.
6. Never put secret keys in frontend code. Use environment variables. Use placeholders like YOUR_API_KEY.
7. Keep the design simple, mobile-friendly, and fast on slow internet.
8. Support Urdu (right-to-left text, Nastaliq font) where noted.

## 9. Important decisions

> Write decisions here so no AI undoes them.

- Handwritten notes = handwriting-style font on lined paper, not real handwriting generation.
- Use Supabase Auth, not custom login.
- Groups are data, not code: adding a new group or changing its subjects must only need new rows in `groups` and `group_subjects`.
- Navigation flow: Board -> Class -> Group (skipped if none) -> Subject -> Chapter -> Topic (shown only if the chapter has topics).
- Do not copy subjects per group. Shared subjects (English, Urdu, etc.) are stored once and linked through `group_subjects`.
- Group and subject lists must be checked against the official syllabus of each board before adding.
- Computer Science is stored as its own row in `groups` (name "Computer Science"), even though it belongs to the General Science stream. No `parent_group_id` for now. If more General Science combinations are added later, revisit this.
- In `group_subjects`, `is_compulsory` = true for English, Urdu, Islamiat and false for Math, Physics, Computer. Each subject row is stored once for the class "First Year (Part I)" and linked to the group.
- Limit uploads per user per day to control AI costs: 10/day.
- Past papers: link to official sources unless the board's terms allow re-hosting.
- The frontend calls the FastAPI backend. The backend enables CORS for the frontend address only (http://localhost:3000 in development, the real domain in production).
- The Supabase service-role key lives ONLY in the backend `.env`. The frontend uses only the public anon key.
- Because the backend can bypass database row-level security, every backend query on notes, attempts, and profiles MUST filter by the logged-in user id from the verified token.
- Notes are created and updated only by the backend. A delete endpoint does not exist yet. Students cannot delete notes directly in the database.
- Student profiles are written only by FastAPI; students cannot update `user_profiles` directly in the database (Option A).
- Attempts are written only by the backend, which decides `is_correct`. Students cannot insert attempts directly.
- Question answers are sent to the student only after they submit an attempt.
- One schema file only: `supabase/schema.sql` (PostgreSQL). Do not create SQLite or duplicate schemas.
- Textbook PDFs (STBB) are used privately for chapter lists and content. They are not hosted on the site or committed to git. Students get links to the official STBB portal.

## 10. Known bugs / to-do

- [ ] Copy chapter lists for English, Urdu, Islamiat, Math, Physics, Computer from the BIEK Part I textbooks (for seed.sql) (English, Urdu, Math, Physics, and Computer added; Islamiat remains)
- [ ] Islamiat chapters: get the Urdu-medium Islamiyat XI-XII book from STBB, and confirm whether BIEK examines Islamiat in Part I.
- [ ] Choose speech-to-text and background job tools before Feature 2

## 11. Change log

| Date | What changed | Who (AI) |
|------|--------------|----------|
| 2026-11-28 | Project started | - |
| 2026-11-28 | Added groups (General Science, Pre-Engineering, Pre-Medical, Commerce): new tables, navigation endpoints, profile | Claude |
| 2026-11-28 | Launch scope set to BIEK, First Year (Part I), Computer Science group; launch subjects added | Claude |
| 2026-11-28 | FastAPI folder structure, auth and CORS decisions, notes status and UUID ids, no separate users table, attempts backend-only | Claude |
| 2026-11-28 | Made Supabase the only database, added the canonical schema/seed, and scaffolded the Next.js + FastAPI launch flow | Codex |
| 2026-11-28 | Restricted notes writes to FastAPI, kept student read access, and added missing lookup indexes | Codex |
| 2026-11-28 | Added textbooks/ to .gitignore and audited backend notes/profile/group access and Supabase key compatibility | Codex |
| 2026-11-28 | Sent the Supabase secret key only as an apikey; kept user access-token verification as a bearer JWT | Codex |
| 2026-11-29 | Enforced backend-only profile updates, Karachi-time upload limits, generic database errors, and schema/index cleanup | ChatGPT |
| 2026-11-29 | Added backend unit tests (Claude); installed dependencies and ran tests: 47 passed, 2 warnings in 2.51s | ChatGPT |
| 2026-11-29 | Added English, Urdu, Math, Physics, and Computer chapter lists to seed.sql from STBB textbooks (editions: English Test Edition/2022 approval, Urdu 2019 syllabus, Math 2024, Physics Test Edition/2023 approval, Computer Test Edition/2026); Islamiat skipped pending Urdu-medium book and Part I confirmation | ChatGPT |
| 2026-11-29 | supabase.py: retry failed connections to Supabase, return 503 when unreachable; 4 new tests (51 total) | Claude |
| 2026-11-29 | Frontend: show backend error messages with retry; no child requests before a parent is selected | ChatGPT |
| 2026-12-01 | Corrected Urdu chapter titles and page mappings from the verified contents; added missing entries and ghazal poets, removed glossary entry | ChatGPT |
| 2026-12-01 | Added topics table, GET /api/topics, Topic dropdown, English topics (40 rows) | Codex |
