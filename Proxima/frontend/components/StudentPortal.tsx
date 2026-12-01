"use client";

import { useEffect, useState, type FormEvent } from "react";
import type { Session } from "@supabase/supabase-js";

import { apiRequest } from "@/lib/api";
import { getSupabaseClient } from "@/lib/supabase";

type Board = { id: number; name: string };
type SchoolClass = { id: number; board_id: number; name: string };
type StudyGroup = { id: number; name: string };
type Subject = { id: number; name: string; is_compulsory: boolean };
type Chapter = { id: number; number: number; title: string };
type Topic = { id: number; number: string; section: string | null; title: string };
type Profile = { board_id: number | null; class_id: number | null; group_id: number | null };
type Question = { id: number; type: "mcq" | "short" | "long"; text: string; options: string[] };
type AttemptResult = { is_correct: boolean; correct_answer: unknown; explanation: string };
type Flashcard = { id: number; front: string; back: string };
type Note = { id: string; chapter_id: number; transcript: string; content: string; status: string; created_at: string };
type StudyError = { message: string; retry: () => void };

const supabase = getSupabaseClient();

export default function StudentPortal() {
  const [session, setSession] = useState<Session | null>(null);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authMessage, setAuthMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [boards, setBoards] = useState<Board[]>([]);
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [groups, setGroups] = useState<StudyGroup[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [topicsChapterId, setTopicsChapterId] = useState<number | null>(null);
  const [boardId, setBoardId] = useState<number | null>(null);
  const [classId, setClassId] = useState<number | null>(null);
  const [groupId, setGroupId] = useState<number | null>(null);
  const [subjectId, setSubjectId] = useState<number | null>(null);
  const [chapterId, setChapterId] = useState<number | null>(null);
  const [topicId, setTopicId] = useState<number | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [answers, setAnswers] = useState<Record<number, AttemptResult>>({});
  const [studyMessage, setStudyMessage] = useState("");
  const [studyError, setStudyError] = useState<StudyError | null>(null);
  const [noteText, setNoteText] = useState("");

  useEffect(() => {
    if (!supabase) return;
    void supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => setSession(nextSession));
    return () => data.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    const token = session?.access_token;
    if (!token) {
      setBoards([]); setClasses([]); setGroups([]); setSubjects([]); setChapters([]);
      setTopics([]); setTopicsChapterId(null); setTopicId(null);
      setQuestions([]); setFlashcards([]); setBoardId(null); setClassId(null); setGroupId(null);
      setSubjectId(null); setChapterId(null);
      return;
    }
    void bootstrap(token);
    // Load a student's saved curriculum when the Supabase session changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session?.access_token]);

  async function runWithRetry(action: () => Promise<void>, fallback: string): Promise<void> {
    try {
      await action();
      setStudyError(null);
    } catch (error) {
      setStudyError({
        message: error instanceof Error ? error.message : fallback,
        retry: () => { void runWithRetry(action, fallback); },
      });
    }
  }

  async function bootstrap(token: string): Promise<void> {
    await runWithRetry(async () => {
      const [boardRows, profile] = await Promise.all([
        apiRequest<Board[]>("/api/boards", token),
        apiRequest<Profile>("/api/profile", token),
      ]);
      setBoards(boardRows);
      const nextBoard = boardRows.find((row) => row.id === profile?.board_id) ?? boardRows[0];
      if (!nextBoard || !Number.isInteger(nextBoard.id) || nextBoard.id <= 0) return;
      setBoardId(nextBoard.id);
      const classRows = await apiRequest<SchoolClass[]>(`/api/classes?board_id=${nextBoard.id}`, token);
      setClasses(classRows);
      const nextClass = classRows.find((row) => row.id === profile?.class_id) ?? classRows[0];
      if (!nextClass || !Number.isInteger(nextClass.id) || nextClass.id <= 0) return;
      setClassId(nextClass.id);
      const groupRows = await apiRequest<StudyGroup[]>(`/api/groups?class_id=${nextClass.id}`, token);
      setGroups(groupRows);
      const nextGroup = groupRows.find((row) => row.id === profile?.group_id) ?? groupRows[0] ?? null;
      setGroupId(nextGroup?.id ?? null);
      await loadSubjects(nextClass.id, nextGroup?.id ?? null, token, profile);
    }, "Could not load your study path.");
  }

  async function loadSubjects(nextClassId: number, nextGroupId: number | null, token: string, profile?: Profile | null): Promise<void> {
    if (!Number.isInteger(nextClassId) || nextClassId <= 0 || (nextGroupId !== null && (!Number.isInteger(nextGroupId) || nextGroupId <= 0))) return;
    const query = new URLSearchParams({ class_id: String(nextClassId) });
    if (nextGroupId !== null) query.set("group_id", String(nextGroupId));
    const subjectRows = await apiRequest<Subject[]>(`/api/subjects?${query.toString()}`, token);
    setSubjects(subjectRows);
    const preferred = profile?.class_id === nextClassId ? subjectRows[0] : undefined;
    setSubjectId(preferred?.id ?? null);
    setChapters([]); setChapterId(null); setQuestions([]); setFlashcards([]);
    setTopics([]); setTopicsChapterId(null); setTopicId(null);
  }

  async function loadChapters(nextSubjectId: number, token: string): Promise<void> {
    if (!Number.isInteger(nextSubjectId) || nextSubjectId <= 0) return;
    const chapterRows = await apiRequest<Chapter[]>(`/api/chapters?subject_id=${nextSubjectId}`, token);
    setChapters(chapterRows);
    const first = chapterRows[0];
    const firstChapterId = first && Number.isInteger(first.id) && first.id > 0 ? first.id : null;
    setChapterId(firstChapterId);
    setTopicId(null);
    if (firstChapterId === null) {
      setTopics([]); setTopicsChapterId(null);
      setQuestions([]); setFlashcards([]); setAnswers({});
      return;
    }
    const [questionRows, flashcardRows, topicRows] = await Promise.all([
      apiRequest<Question[]>(`/api/questions?chapter_id=${firstChapterId}`, token),
      apiRequest<Flashcard[]>(`/api/flashcards?chapter_id=${firstChapterId}`, token),
      apiRequest<Topic[]>(`/api/topics?chapter_id=${firstChapterId}`, token),
    ]);
    setQuestions(questionRows);
    setFlashcards(flashcardRows);
    setTopics(topicRows);
    setTopicsChapterId(firstChapterId);
    setAnswers({});
  }

  async function saveProfile(nextBoard: number, nextClass: number, nextGroup: number | null, token: string): Promise<void> {
    await apiRequest<Profile>("/api/profile", token, {
      method: "PUT",
      body: JSON.stringify({ board_id: nextBoard, class_id: nextClass, ...(nextGroup === null ? {} : { group_id: nextGroup }) }),
    });
  }

  async function handleAuth(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!supabase) {
      setAuthMessage("Add the Supabase URL and public anon key to frontend/.env.local to enable accounts.");
      return;
    }
    setBusy(true); setAuthMessage("");
    try {
      if (mode === "signup") {
        const { data, error } = await supabase.auth.signUp({
          email,
          password,
          options: { data: { display_name: name.trim() } },
        });
        if (error) throw error;
        if (data.session) setSession(data.session);
        else setAuthMessage("Check your email to confirm your account, then sign in.");
      } else {
        const { data, error } = await supabase.auth.signInWithPassword({ email, password });
        if (error) throw error;
        setSession(data.session);
      }
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleBoardChange(value: string): Promise<void> {
    if (!session) return;
    const nextBoardId = Number(value);
    if (!Number.isInteger(nextBoardId) || nextBoardId <= 0) return;
    setBoardId(nextBoardId);
    await runWithRetry(async () => {
      const rows = await apiRequest<SchoolClass[]>(`/api/classes?board_id=${nextBoardId}`, session.access_token);
      setClasses(rows);
      const nextClass = rows[0];
      if (!nextClass || !Number.isInteger(nextClass.id) || nextClass.id <= 0) {
        setClassId(null); setGroups([]); setGroupId(null); setSubjects([]); setChapters([]); setSubjectId(null); setChapterId(null);
        setTopics([]); setTopicsChapterId(null); setTopicId(null);
        return;
      }
      setClassId(nextClass.id);
      const nextGroups = await apiRequest<StudyGroup[]>(`/api/groups?class_id=${nextClass.id}`, session.access_token);
      setGroups(nextGroups);
      const nextGroup = nextGroups[0] ?? null;
      setGroupId(nextGroup?.id ?? null);
      await loadSubjects(nextClass.id, nextGroup?.id ?? null, session.access_token);
      await saveProfile(nextBoardId, nextClass.id, nextGroup?.id ?? null, session.access_token);
    }, "Could not load classes.");
  }

  async function handleClassChange(value: string): Promise<void> {
    if (!session || boardId === null) return;
    const nextClassId = Number(value);
    if (!Number.isInteger(boardId) || boardId <= 0 || !Number.isInteger(nextClassId) || nextClassId <= 0) return;
    setClassId(nextClassId);
    await runWithRetry(async () => {
      const rows = await apiRequest<StudyGroup[]>(`/api/groups?class_id=${nextClassId}`, session.access_token);
      setGroups(rows);
      const nextGroup = rows[0] ?? null;
      setGroupId(nextGroup?.id ?? null);
      await loadSubjects(nextClassId, nextGroup?.id ?? null, session.access_token);
      await saveProfile(boardId, nextClassId, nextGroup?.id ?? null, session.access_token);
    }, "Could not load groups.");
  }

  async function handleGroupChange(value: string): Promise<void> {
    if (!session || boardId === null || classId === null) return;
    const nextGroupId = value ? Number(value) : null;
    if (!Number.isInteger(boardId) || boardId <= 0 || !Number.isInteger(classId) || classId <= 0 || (nextGroupId !== null && (!Number.isInteger(nextGroupId) || nextGroupId <= 0))) return;
    setGroupId(nextGroupId);
    await runWithRetry(async () => {
      await loadSubjects(classId, nextGroupId, session.access_token);
      await saveProfile(boardId, classId, nextGroupId, session.access_token);
    }, "Could not load subjects.");
  }

  async function handleSubjectChange(value: string): Promise<void> {
    if (!session) return;
    const nextSubjectId = Number(value);
    if (!Number.isInteger(nextSubjectId) || nextSubjectId <= 0) return;
    setSubjectId(nextSubjectId);
    await runWithRetry(() => loadChapters(nextSubjectId, session.access_token), "Could not load chapters.");
  }

  async function handleChapterChange(value: string): Promise<void> {
    if (!session) return;
    const nextChapterId = Number(value);
    if (!Number.isInteger(nextChapterId) || nextChapterId <= 0) return;
    setChapterId(nextChapterId);
    setTopicId(null);
    await runWithRetry(async () => {
      const [questionRows, flashcardRows, topicRows] = await Promise.all([
        apiRequest<Question[]>(`/api/questions?chapter_id=${nextChapterId}`, session.access_token),
        apiRequest<Flashcard[]>(`/api/flashcards?chapter_id=${nextChapterId}`, session.access_token),
        apiRequest<Topic[]>(`/api/topics?chapter_id=${nextChapterId}`, session.access_token),
      ]);
      setQuestions(questionRows); setFlashcards(flashcardRows);
      setTopics(topicRows); setTopicsChapterId(nextChapterId);
      setAnswers({});
    }, "Could not load this chapter.");
  }

  async function submitAnswer(question: Question, selectedAnswer: string): Promise<void> {
    if (!session) return;
    await runWithRetry(async () => {
      const result = await apiRequest<AttemptResult>("/api/attempts", session.access_token, {
        method: "POST",
        body: JSON.stringify({ question_id: question.id, selected_answer: selectedAnswer }),
      });
      setAnswers((current) => ({ ...current, [question.id]: result }));
    }, "Could not submit your answer.");
  }

  async function uploadNote(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!session || chapterId === null) return;
    const form = event.currentTarget;
    const input = form.elements.namedItem("file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) { setStudyMessage("Choose a text or Markdown note file."); return; }
    const body = new FormData(); body.append("file", file); body.append("chapter_id", String(chapterId));
    await runWithRetry(async () => {
      setStudyMessage("Uploading notes…");
      const job = await apiRequest<{ job_id: string; status: string }>("/api/notes/upload", session.access_token, { method: "POST", body });
      let status = job.status;
      for (let count = 0; status === "processing" && count < 30; count += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 1000));
        const result = await apiRequest<{ status: string }>(`/api/notes/status/${job.job_id}`, session.access_token);
        status = result.status;
      }
      if (status !== "done") throw new Error(status === "failed" ? "Note processing failed." : "Note processing is taking longer than expected.");
      const note = await apiRequest<Note>(`/api/notes/${job.job_id}`, session.access_token);
      setNoteText(note.content || note.transcript);
      setStudyMessage("Notes ready.");
      form.reset();
    }, "Note upload failed.");
  }

  async function signOut(): Promise<void> {
    await supabase?.auth.signOut();
    setSession(null);
  }

  if (!session) {
    return (
      <main className="auth-screen">
        <div className="auth-card">
          <a className="brand" href="#home"><span className="brand-mark">B</span> brightpath</a>
          <p className="eyebrow">A little progress, every day</p>
          <h1>{mode === "login" ? "Welcome back." : "Let's get started."}</h1>
          <p className="muted">Sign in with your Brightpath student account.</p>
          <form className="auth-form" onSubmit={handleAuth}>
            {mode === "signup" && <label>Your name<input value={name} onChange={(event) => setName(event.target.value)} required minLength={2} autoComplete="name" /></label>}
            <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" /></label>
            <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} autoComplete={mode === "signup" ? "new-password" : "current-password"} /></label>
            <button className="button primary" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}</button>
          </form>
          {authMessage && <p className="feedback" role="status">{authMessage}</p>}
          <p className="auth-switch">
            {mode === "login" ? "New to Brightpath?" : "Already have an account?"}{" "}
            <button className="link-button" onClick={() => { setMode(mode === "login" ? "signup" : "login"); setAuthMessage(""); }}>
              {mode === "login" ? "Create an account" : "Log in"}
            </button>
          </p>
          {!supabase && <p className="config-hint">Replace the <code>PASTE_</code> placeholders in <code>frontend/.env.local</code> with your Supabase project URL and publishable key, then restart the frontend.</p>}
        </div>
      </main>
    );
  }

  return (
    <main className="portal-shell">
      <header className="topbar">
        <a className="brand" href="#home"><span className="brand-mark">B</span> brightpath</a>
        <div className="account-menu"><span>{session.user.email}</span><button className="button subtle" onClick={signOut}>Sign out</button></div>
      </header>
      <section className="welcome-row">
        <div><p className="eyebrow">Your learning space</p><h1>Make room for <em>what's next.</em></h1><p className="muted">Choose your BIEK study path and explore what you’re learning.</p></div>
        <span className="board-pill">BIEK · First Year</span>
      </section>
      <section className="panel curriculum-panel">
        <div className="panel-heading"><div><p className="eyebrow">Study path</p><h2>Pick up where you left off.</h2></div><span className="step-label">Board → Class → Group → Subject → Chapter → Topic</span></div>
        <div className="select-grid">
          <label>Board<select value={boardId ?? ""} onChange={(event) => void handleBoardChange(event.target.value)}><option value="">Choose board</option>{boards.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}</select></label>
          <label>Class<select value={classId ?? ""} onChange={(event) => void handleClassChange(event.target.value)}><option value="">Choose class</option>{classes.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}</select></label>
          {groups.length > 0 && <label>Group<select value={groupId ?? ""} onChange={(event) => void handleGroupChange(event.target.value)}><option value="">Choose group</option>{groups.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}</select></label>}
          <label>Subject<select value={subjectId ?? ""} onChange={(event) => void handleSubjectChange(event.target.value)}><option value="">Choose subject</option>{subjects.map((row) => <option key={row.id} value={row.id}>{row.name}{row.is_compulsory ? " · Compulsory" : ""}</option>)}</select></label>
          <label>Chapter<select value={chapterId ?? ""} onChange={(event) => void handleChapterChange(event.target.value)}><option value="">Choose chapter</option>{chapters.map((row) => <option key={row.id} value={row.id}>{row.number}. {row.title}</option>)}</select></label>
          {chapterId !== null && topicsChapterId === chapterId && topics.length > 0 && <label>Topic<select value={topicId ?? ""} onChange={(event) => setTopicId(event.target.value ? Number(event.target.value) : null)}><option value="">Choose topic</option>{topics.map((topic) => <option key={topic.id} value={topic.id}>{topic.section ? `${topic.number} ${topic.section}: ${topic.title}` : `${topic.number} ${topic.title}`}</option>)}</select></label>}
        </div>
        {studyError && <div className="feedback" role="alert"><span>{studyError.message}</span>{" "}<button className="link-button" onClick={studyError.retry}>Try again</button></div>}
        {studyMessage && <p className="feedback" role="status">{studyMessage}</p>}
        {chapters.length === 0 && subjectId !== null && <p className="empty-state">No official chapter list has been added for this subject yet.</p>}
      </section>
      <div className="content-grid">
        <section className="panel">
          <div className="panel-heading"><div><p className="eyebrow">Question bank</p><h2>Practice a little.</h2></div></div>
          {questions.length === 0 ? <p className="muted">Questions will appear when a chapter and question set are added.</p> : <div className="question-list">{questions.map((question, index) => <article className="question-card" key={question.id}>
            <h3>{index + 1}. {question.text}</h3>
            {question.type === "mcq" && <div className="option-list">{question.options.map((option) => <button className="option-button" key={option} disabled={Boolean(answers[question.id])} onClick={() => void submitAnswer(question, option)}>{option}</button>)}</div>}
            {answers[question.id] && <p className={answers[question.id].is_correct ? "answer-feedback correct" : "answer-feedback"}>{answers[question.id].is_correct ? "Correct. " : `Answer: ${String(answers[question.id].correct_answer)}. `}{answers[question.id].explanation}</p>}
          </article>)}</div>}
        </section>
        <section className="panel">
          <div className="panel-heading"><div><p className="eyebrow">Your notes</p><h2>Keep it together.</h2></div></div>
          <form className="upload-form" onSubmit={uploadNote}>
            <label>Upload text notes<input name="file" type="file" accept=".txt,.md,text/plain,text/markdown" required /></label>
            <button className="button primary" type="submit" disabled={chapterId === null}>Upload notes</button>
          </form>
          <p className="muted small-text">Text and Markdown files up to 5 MB. Audio/video transcription is not enabled yet.</p>
          {noteText && <pre className="note-preview">{noteText}</pre>}
          <h3 className="subheading">Flashcards</h3>
          {flashcards.length === 0 ? <p className="muted">No flashcards for this chapter yet.</p> : <div className="flashcard-list">{flashcards.map((card) => <details className="flashcard" key={card.id}><summary>{card.front}</summary><p>{card.back}</p></details>)}</div>}
        </section>
      </div>
      <footer className="footer-note">Your account is managed by Supabase Auth. Your profile and notes are tied to your signed-in account.</footer>
    </main>
  );
}
