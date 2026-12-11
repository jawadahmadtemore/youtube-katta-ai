# YouTube AI Autopilot — Frontend

Next.js 14 (App Router) + React 18 + TypeScript + Tailwind CSS. Hand-written
shadcn/ui-style primitives in `components/ui/` (no shadcn CLI install needed).

## Run

```bash
cp .env.example .env.local   # set NEXT_PUBLIC_API_URL to the FastAPI backend
npm install
npm run dev                  # http://localhost:3000
npm run build && npm start
```

Docker: `docker build -t yt-autopilot-frontend . && docker run -p 3000:3000 yt-autopilot-frontend`

## Structure

- `app/` — landing (`/`), auth (`/login`, `/register`), dashboard routes under `app/(dashboard)/`
- `components/layout/` — Sidebar, Topbar, ThemeToggle
- `components/ui/` — button, card, input, textarea, select, badge, dialog, tabs, progress, table
- `components/domain/` — PipelineStepper, ProjectCard, VideoCard, StatCard, ApprovalPanel, UploadProgress, SeoScore, ChannelCard
- `lib/` — `api.ts` (typed axios client, JWT from localStorage), `types.ts`, `utils.ts`, `mock-data.ts` (demo fallback only, labelled DEMO)

## Key rules

- Nothing publishes without human approval: `ApprovalPanel` gates upload and
  publish separately; the 12-stage pipeline (`PipelineStepper`) requires an
  explicit approve / reject / request-revision at each gate.
- When the API is unreachable, pages fall back to labelled demo data so the UI
  can still be explored; a "Demo data" banner is shown in that case.
- No secrets in this repo. API keys are managed in Settings / API Keys and
  stored server-side via the backend.
