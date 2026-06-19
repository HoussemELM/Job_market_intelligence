# DZ.IT — Algeria IT Jobs Market Intelligence (Frontend)

A modern, production-style analytics dashboard exploring the Algerian
IT job market. Built as a frontend-first project: every page renders
realistic mock data through a clean service layer, so wiring a real
backend later is a one-line change per service.

> Inspired by Tableau, PowerBI, and modern SaaS analytics platforms.
> Designed for recruiters, professors, and technical audiences.

---

## Stack

| Layer            | Tech                                              |
| ---------------- | ------------------------------------------------- |
| Core             | React 18 · Vite · TypeScript                      |
| Styling          | TailwindCSS · CSS variables · custom dark theme   |
| UI primitives    | shadcn-style components built on Radix UI         |
| Charts           | Recharts (bar/line/area/pie/radar/radial) · Nivo (treemap, heatmap) |
| Animation        | Framer Motion (subtle, professional)              |
| Icons            | Lucide React                                      |
| State            | Zustand (theme, filters, chat)                    |
| Routing          | React Router (lazy-loaded routes)                 |
| Data fetching    | Axios + a thin `useApi` hook (swap for React Query when you need cache) |

---

## Getting started

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
npm run build        # production build
npm run typecheck    # tsc --noEmit
```

Node ≥ 18 is recommended.

---

## Folder structure

```
frontend/
├── public/
├── src/
│   ├── assets/
│   ├── components/
│   │   ├── layout/        # Sidebar, TopBar, Breadcrumbs, Layout
│   │   ├── charts/        # Chart wrappers (Recharts + Nivo) + KpiCard
│   │   ├── filters/       # MultiSelectFilter, FilterBar
│   │   ├── chatbot/       # Chat UI primitives
│   │   ├── storytelling/  # StorySection, StatHighlight
│   │   └── ui/            # shadcn-style primitives
│   │
│   ├── pages/             # one file per route
│   ├── routes/            # route table + nav config
│   ├── hooks/             # useApi, useTheme
│   ├── services/          # API-ready service layer (mock + real)
│   ├── store/             # Zustand stores (theme/filters/chat)
│   ├── data/              # Mock JSON-shaped datasets
│   ├── types/             # Domain TypeScript types
│   ├── lib/               # cn(), sleep(), clamp()
│   ├── utils/             # format(), colors(), nivoTheme
│   ├── styles/            # (reserved)
│   └── index.css          # Tailwind base + design tokens
└── README.md
```

---

## Architecture & design principles

### 1. Pages don't know about data sources
Every page hits a `*Service` (e.g. `jobsService`, `skillsService`). The
service decides whether to resolve from local mock data or hit the
backend. Pages will not change when the backend lands.

### 2. Mock-first, API-ready
Services check `USE_MOCK` (true when `VITE_USE_MOCK !== "false"` and no
`VITE_API_BASE_URL` is set). When the backend is connected:

```bash
# .env.local
VITE_API_BASE_URL=http://localhost:8000/api
VITE_USE_MOCK=false
```

Each service's real-API branch already exists — only the endpoint
paths may need to be adjusted to match your final API contract.

### 3. Typed contract
`src/types/index.ts` defines the planned API contract (Job, KpiSummary,
SalaryRange, ChatMessage, …). The mock data conforms to it, and the
backend should produce it. Any deviation will surface at compile-time.

### 4. Theming
`src/index.css` declares HSL tokens for `light` and `dark` themes.
Tailwind reads them via `hsl(var(--…))`. Charts read them through
`src/utils/colors.ts` so a theme toggle just swaps the CSS class — no
chart re-render needed.

### 5. Animations
Framer Motion is used sparingly: page transitions, KPI counters,
storytelling scroll reveals, chat bubble entries. Avoids stagger
cascades or bouncy effects.

### 6. Accessibility
- Semantic landmarks (`<aside>`, `<header>`, `<main>`, `<nav>`)
- Keyboard-navigable filters and sidebar (built on Radix primitives)
- Sufficient contrast in both light and dark themes
- Animated counters obey `prefers-reduced-motion` via Tailwind

---

## Routes

| Path             | Page                  | Purpose                                  |
| ---------------- | --------------------- | ---------------------------------------- |
| `/`              | Dashboard             | Executive overview · KPIs · top charts   |
| `/market`        | Market Overview       | Interactive exploration + filters        |
| `/skills`        | Skills Analysis       | Technology demand · radar · treemap      |
| `/companies`     | Companies             | Hiring leaderboard + spotlight cards     |
| `/locations`     | Locations             | Algeria map + regional split             |
| `/salaries`      | Salary Insights       | Box-plot by role · experience medians    |
| `/trends`        | Hiring Trends         | Time-series + seasonal commentary        |
| `/storytelling`  | Storytelling          | 5-chapter scroll narrative               |
| `/assistant`     | AI Assistant          | Chat UI, streaming, quick prompts        |
| `/dataset`       | About Dataset         | Sources · pipeline · schema · caveats    |

---

## Connecting a backend

The frontend expects a simple JSON envelope:

```ts
{ data: T, meta?: { total?, page?, pageSize? } }
```

Minimum endpoints (all GET unless noted):

```
GET  /jobs/summary       → KpiSummary
GET  /jobs/categories    → CategoryStat[]
GET  /jobs/heatmap       → HeatmapCell[]
GET  /jobs               → Job[]            (query filters supported)
GET  /skills             → SkillStat[]
GET  /companies          → CompanyStat[]
GET  /locations          → CityStat[]
GET  /trends             → TrendPoint[]
GET  /salaries           → SalaryRange[]
GET  /salaries/experience→ ExperienceSalaryPoint[]
GET  /insights           → StoryInsight[]
POST /chat               → { reply, references? }
```

A FastAPI / Flask / Node Express implementation can serve all of the
above with minimal logic on top of the EDA Notebook outputs.

To stream chat responses, swap the mock `sendMessageStream` in
`services/chatService.ts` for `fetch` + `ReadableStream`.

---

## Mock data

Lives in `src/data/`:

- `jobs.ts` — 120 synthetic listings + KPI summary + heatmap + category mix
- `skills.ts` — top 40 skills with group + growth
- `companies.ts` — 20 hiring employers
- `locations.ts` — 15 wilayas with growth + coords (for the SVG map)
- `trends.ts` — 18-month monthly trend (total, remote, employers)
- `salaries.ts` — distribution by role + median by experience
- `insights.ts` — curated narrative blocks

Data shapes match the API types exactly, so replacing the mock
imports with `apiClient.get(...)` calls is a 1-line change inside each
service.

---

## Roadmap (frontend)

- [ ] React Query for cache + suspense
- [ ] Geo map with real GeoJSON of Algeria wilayas
- [ ] User accounts + saved filters
- [ ] Streaming chat backed by SSE
- [ ] PWA install + offline cache

---

## License

Educational project — part of the *Job Market Intelligence Dashboard*
final-year work.

---

## First-run note

If you cloned this and see TypeScript "Cannot find module" errors in your
editor, run `npm install` from the `frontend/` folder once — all
dependencies are declared in `package.json` and resolved by Vite at
runtime. The dashboard runs entirely on mock data out of the box,
so `npm run dev` works with no environment configuration.
