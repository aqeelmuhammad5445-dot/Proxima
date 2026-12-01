# Brightpath Next.js frontend

Copy `.env.example` to `.env.local`, then set the public Supabase URL and anon key plus the FastAPI URL. Never put the Supabase service-role key in this folder or in a `NEXT_PUBLIC_` variable.

This project uses pnpm. Install dependencies and start the frontend:

```powershell
cd frontend
pnpm install
pnpm dev
```

Open `http://localhost:3000`. Student sign-in and sign-up use Supabase Auth. The study path loads board, class, group, subject, and chapter data from FastAPI.
