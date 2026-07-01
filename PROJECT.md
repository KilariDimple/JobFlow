# Job Search Platform — Full Technical Reference

> Upgraded from a single-page cold email generator into a full job-search + tracking + cold-email platform.

---

## Table of Contents
1. [What This Does](#what-this-does)
2. [Architecture Overview](#architecture-overview)
3. [Folder Structure](#folder-structure)
4. [Component Deep-Dive](#component-deep-dive)
   - [Database Layer](#database-layer)
   - [Models](#models)
   - [Services](#services)
   - [Job Source Connectors](#job-source-connectors)
   - [API Routers](#api-routers)
   - [FastAPI Entry Point](#fastapi-entry-point)
   - [Streamlit Frontend](#streamlit-frontend)
   - [Chrome Extension](#chrome-extension)
5. [API Reference](#api-reference)
6. [Import / Wiring Map](#import--wiring-map)
7. [Environment Variables](#environment-variables)
8. [Build & Run Locally](#build--run-locally)
9. [Adding New Job Sources](#adding-new-job-sources)
10. [Migrating to PostgreSQL](#migrating-to-postgresql)
11. [Known Limitations](#known-limitations)

---

## What This Does

| Feature | Details |
|---------|---------|
| **Cold Email Generator** | Paste any careers-page URL → LLM extracts job postings → matches your portfolio via ChromaDB → writes personalized emails using *your* name and pitch |
| **Multi-source Job Board** | Fetches from Greenhouse, Lever, Adzuna, Remotive, RemoteOK, Unstop; deduped by URL; stored in SQLite |
| **Smart Filters** | Filter by recency (24h / 48h / 3d / 7d), experience level (Intern → Lead), field/domain tag, remote toggle, keyword search |
| **Application Tracker** | Save/Apply/Interview/Reject/Offer status per job; notes field; sortable history |
| **ATS Score Checker** | Rule-based keyword overlap (60%) + LLM qualitative review (40%) = 0–100 score with matched/missing keywords and format flags |
| **Resume Upload & Parse** | PDF → pdfplumber text extraction → LLM structures into JSON (skills, experience, education) |
| **GitHub Project Sync** | Pulls public repos from GitHub API → stored in DB → loaded into ChromaDB for portfolio matching |
| **User Profile** | Name, email, phone, pitch, LinkedIn, GitHub, portfolio URL — auto-populates cold email forms |
| **Chrome Extension (Phase 8)** | Reads profile from localhost:8000 → autofills Workday / Wellfound / Greenhouse / Lever forms |

---

## Architecture Overview

```
┌─────────────────────────────────────────┐
│          Streamlit Frontend              │
│  frontend/streamlit_app.py              │
│  5 pages: Email / Jobs / Apps /         │
│  ATS / Profile                          │
└──────────────┬──────────────────────────┘
               │ HTTP (httpx, localhost:8000)
               ▼
┌─────────────────────────────────────────┐
│         FastAPI Backend                  │
│  backend/main.py                        │
│                                          │
│  Routers:                               │
│   /generate-email   (email_gen.py)      │
│   /jobs             (jobs.py)           │
│   /profile          (profile.py)        │
│   /profile/resume   (resume.py)         │
│   /applications     (applications.py)  │
└───────┬──────────────────────┬──────────┘
        │                      │
        ▼                      ▼
┌──────────────┐     ┌──────────────────────┐
│  SQLite DB   │     │  ChromaDB            │
│  jobsearch   │     │  vectorstore/        │
│  .db         │     │  (portfolio index)   │
└──────────────┘     └──────────────────────┘
        │
        ▼
┌──────────────────────────────────────────┐
│  External APIs                           │
│  Groq (LLM) · Greenhouse · Lever        │
│  Adzuna · Remotive · RemoteOK · Unstop  │
│  GitHub                                  │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│  Chrome Extension                        │
│  chrome-extension/                       │
│  Reads GET /profile → fills ATS forms   │
└──────────────────────────────────────────┘
```

---

## Folder Structure

```
cold-mail-generator-gen-ai/
│
├── app/                            # ORIGINAL app (kept for reference, untouched)
│   ├── main.py                     # Old Streamlit entry point
│   ├── chains.py                   # Old LLM chain
│   ├── portfolio.py                # Old ChromaDB logic
│   ├── utils.py                    # Old clean_text()
│   └── resource/
│       └── my_portfolio.csv        # Portfolio data (still used as fallback)
│
├── backend/                        # FastAPI backend
│   ├── __init__.py
│   ├── main.py                     # App factory, router includes, startup hook
│   ├── database.py                 # SQLAlchemy engine, session, init_db()
│   │
│   ├── models/                     # ORM models (SQLAlchemy 2.0 Mapped style)
│   │   ├── __init__.py             # Re-exports all models (required for Alembic)
│   │   ├── user.py                 # User (placeholder, no auth yet)
│   │   ├── resume.py               # Resume (uploaded PDFs)
│   │   ├── project.py              # Project (CSV + GitHub repos)
│   │   ├── job_listing.py          # JobListing (all fetched jobs, unique by apply_url)
│   │   ├── application.py          # Application (job tracking)
│   │   └── profile.py              # Profile (single-user profile + pitch)
│   │
│   ├── schemas/                    # Pydantic I/O schemas
│   │   ├── __init__.py
│   │   └── job_listing.py          # JobListingOut, JobsResponse
│   │
│   ├── routers/                    # FastAPI route handlers
│   │   ├── __init__.py
│   │   ├── email_gen.py            # POST /generate-email
│   │   ├── jobs.py                 # GET /jobs + POST /jobs/refresh
│   │   ├── resume.py               # POST/GET /profile/resume + POST /profile/resume/ats-score
│   │   ├── profile.py              # GET/PUT /profile + POST /profile/links
│   │   └── applications.py         # POST/GET/PATCH /applications
│   │
│   ├── services/                   # Business logic
│   │   ├── __init__.py
│   │   ├── email_chain.py          # Chain class (Groq LLM, job extraction + email writing)
│   │   ├── portfolio.py            # Portfolio class (ChromaDB vector search)
│   │   ├── utils.py                # clean_text, classify_experience_level, classify_field_tags
│   │   ├── resume_parser.py        # PDF text extraction + LLM structuring
│   │   ├── ats_scorer.py           # Keyword overlap + LLM ATS scoring
│   │   ├── github_fetcher.py       # GitHub public API → Project upserts
│   │   │
│   │   └── connectors/             # Job source connectors
│   │       ├── __init__.py
│   │       ├── greenhouse.py       # Greenhouse public board API
│   │       ├── lever.py            # Lever public postings API
│   │       ├── adzuna.py           # Adzuna (disabled without API key)
│   │       ├── remotive.py         # Remotive remote jobs
│   │       ├── remoteok.py         # RemoteOK
│   │       └── unstop.py           # Unstop (best-effort, never crashes pipeline)
│   │
│   └── alembic/                    # DB migrations
│       ├── env.py                  # Imports backend.models for autogenerate
│       ├── script.py.mako
│       └── versions/
│           └── 05ef89e1019e_initial_schema.py
│
├── frontend/
│   └── streamlit_app.py            # Full multi-page Streamlit UI
│
├── chrome-extension/               # Manifest V3 Chrome extension (Phase 8)
│   ├── manifest.json
│   ├── background.js               # Service worker, fetches profile from API
│   ├── content.js                  # Field-matcher, autofill logic
│   ├── popup.html                  # Extension popup UI
│   └── popup.js                    # Popup controller
│
├── vectorstore/                    # ChromaDB persistent storage (auto-created)
├── jobsearch.db                    # SQLite database (auto-created on first run)
├── alembic.ini                     # Alembic config (points to backend/alembic, SQLite URL)
├── requirements.txt                # All Python dependencies
├── .env.example                    # Template for required env vars
└── .env                            # Your actual secrets (gitignored)
```

---

## Component Deep-Dive

### Database Layer

**`backend/database.py`**

- Creates a SQLAlchemy engine from `DATABASE_URL` env var (default: `sqlite:///./jobsearch.db`)
- `get_db()` — FastAPI dependency that yields a session and closes it after each request
- `init_db()` — called on FastAPI startup; creates all tables if they don't exist (fallback if Alembic isn't used)
- SQLite connection uses `check_same_thread=False` (required for FastAPI's threaded request handling)
- Postgres migration: just change `DATABASE_URL` — all models use portable SQLAlchemy types

---

### Models

All models use **SQLAlchemy 2.0 `Mapped` annotation style**. Safe to migrate to Postgres with zero code changes.

| Model | Table | Key fields |
|-------|-------|-----------|
| `User` | `users` | id, name, email — placeholder, no auth |
| `Resume` | `resumes` | id, filename, raw_text (full PDF text), parsed_json (LLM-structured), uploaded_at |
| `Project` | `projects` | id, name, description, languages (JSON), url, source (`csv`\|`github`), techstack (text for embedding) |
| `JobListing` | `job_listings` | id, source_platform, title, company, location, description, posted_at, **apply_url (UNIQUE)**, experience_level, field_tags (JSON), remote, fetched_at |
| `Application` | `applications` | id, job_id (FK→job_listings), status, applied_at, notes |
| `Profile` | `profiles` | id, full_name, email, phone, address, work_auth_status, github_url, linkedin_url, portfolio_url, **pitch** (used in cold emails), education_history (JSON), work_history (JSON), resume_id |

**Deduplication**: `apply_url` has a `UNIQUE` constraint on `job_listings`. On refresh, any job with an existing URL is silently skipped.

**Relationship**:
- `JobListing` → `Application` (one-to-many via `applications` relationship)
- `Application` → `JobListing` (many-to-one via `job` back-reference)

---

### Services

#### `backend/services/email_chain.py`
Wraps Groq's `llama-3.1-70b-versatile` via LangChain.

- **`extract_jobs(cleaned_text)`** — sends scraped page text to LLM, returns a list of job dicts: `{role, experience, skills, description}`
- **`write_mail(job, links, sender_name, sender_pitch)`** — generates a cold email in first person using the user's real name and pitch (not hardcoded Mohan/AtliQ)
- Both methods use `PromptTemplate` + `JsonOutputParser`/raw output
- Temperature = 0 (deterministic)
- Lazy-initialized in the router (not imported at module load time, avoids startup failure if GROQ_API_KEY is missing)

#### `backend/services/portfolio.py`
ChromaDB-backed portfolio for semantic skill matching.

- Loads from `app/resource/my_portfolio.csv` on first call if ChromaDB collection is empty
- **`load_projects_from_db(db)`** — call this after GitHub sync; re-embeds all DB projects into ChromaDB
- **`query_links(skills)`** — given a list of skill strings, returns top-2 most similar portfolio links
- Vectorstore persists to `vectorstore/` directory (gitignored)

#### `backend/services/utils.py`
Three functions:

- **`clean_text(text)`** — strips HTML, URLs, special chars from scraped page content
- **`classify_experience_level(title, description)`** — keyword rules → `Intern|Entry|Mid|Senior|Lead`
- **`classify_field_tags(title, description)`** — keyword rules → list of `["Frontend", "Backend", "AI/ML", ...]`

Both classifiers run on every fetched job at upsert time and store results in `JobListing`.

#### `backend/services/resume_parser.py`
- **`extract_text_from_pdf(file_bytes)`** — uses pdfplumber to extract plain text from each page
- **`structure_resume(raw_text)`** — sends text to Groq LLM, returns `{skills, experience, education, contact}`

#### `backend/services/ats_scorer.py`
Hybrid scoring:

1. **Rule-based** (`rule_based_score`): extracts keywords from JD (filtering stopwords), finds overlap with resume keywords → base score 0–100
2. **LLM qualitative** (`llm_qualitative_review`): Groq review returns `{qualitative_score, missing_skills, format_flags, explanation}`
3. **Final** = `rule_score * 0.6 + llm_score * 0.4`

Returns: `{score, matched_keywords, missing_keywords, format_flags, explanation}`

#### `backend/services/github_fetcher.py`
- Hits `GET /users/{username}/repos` (public, no auth required)
- For each non-forked repo, fetches language breakdown from `GET /repos/{username}/{repo}/languages`
- Upserts into `projects` table (update if URL exists, insert if new)
- Optional `GITHUB_TOKEN` env var raises rate limit from 60 → 5000 req/hr

---

### Job Source Connectors

All connectors return a list of dicts matching the `JobListing` schema. All dates normalized to UTC `datetime` objects. All have `remote` bool derived from title/description keyword check.

| Connector | API | Auth | Notes |
|-----------|-----|------|-------|
| **Greenhouse** | `boards-api.greenhouse.io/v1/boards/{company}/jobs` | None | Companies from `GREENHOUSE_COMPANIES` env var (comma-separated slugs) |
| **Lever** | `api.lever.co/v0/postings/{company}?mode=json` | None | Companies from `LEVER_COMPANIES` env var |
| **Adzuna** | `api.adzuna.com/v1/api/jobs/{country}/search/1` | API key required | Silently skipped if `ADZUNA_APP_ID` not set |
| **Remotive** | `remotive.com/api/remote-jobs` | None | All jobs are remote |
| **RemoteOK** | `remoteok.com/api` | None | First array element is metadata — skipped |
| **Unstop** | `unstop.com/api/public/opportunity/search-result` | None | **Unofficial** — wrapped in `try/except`, never crashes the pipeline |

---

### API Routers

#### `backend/routers/email_gen.py` — prefix: `/generate-email`
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/generate-email` | Body: `{url, sender_name, sender_pitch}` → scrapes URL, extracts jobs, matches portfolio, returns emails |

#### `backend/routers/jobs.py` — prefix: `/jobs`
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/jobs/refresh` | Runs all connectors, upserts into DB. Returns per-source stats. |
| `GET` | `/jobs` | Paginated job list. Query params: `page`, `limit`, `search`, `posted_within`, `experience_level`, `field_tag`, `remote`, `source_platform` |

#### `backend/routers/resume.py` — no prefix
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/profile/resume` | Multipart PDF upload → extract → LLM parse → store → return `{id, parsed}` |
| `GET` | `/profile/resume/{id}` | Fetch stored resume by ID |
| `POST` | `/profile/resume/ats-score` | Body: `{resume_id, job_description}` → returns ATS score object |

#### `backend/routers/profile.py` — prefix: `/profile`
| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/profile` | Returns single profile (creates empty one if none exists) |
| `PUT` | `/profile` | Update profile fields (partial update, only non-null fields applied) |
| `POST` | `/profile/links` | Save `{github_username, linkedin_url}` — triggers GitHub project sync |

#### `backend/routers/applications.py` — prefix: `/applications`
| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/applications` | Body: `{job_id, status, notes}` — creates or updates (idempotent by job_id) |
| `GET` | `/applications` | List all applications, optional `?status=` filter |
| `PATCH` | `/applications/{id}` | Update `status` and/or `notes` |

#### `backend/main.py`
| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Returns `{"status": "ok"}` |

---

### FastAPI Entry Point

**`backend/main.py`**

- Loads `.env` on import via `load_dotenv()`
- Adds CORS middleware (allows `*` — single-user local app)
- `@app.on_event("startup")` calls `init_db()` which runs `Base.metadata.create_all()`
- Includes all 5 routers

---

### Streamlit Frontend

**`frontend/streamlit_app.py`** — single file, sidebar navigation, all API calls via `httpx.Client`.

| Page | What it does |
|------|-------------|
| **📧 Cold Email Generator** | URL + name/pitch input (auto-fills from saved profile) → POST `/generate-email` → shows emails |
| **💼 Job Board** | Filters + refresh button → GET `/jobs` with params → card view with Apply link, Save button, inline ATS check and email generator |
| **📊 My Applications** | GET `/applications` → status selectbox per row → PATCH on update → notes field |
| **🎯 ATS Checker** | Resume ID + JD text area → POST `/profile/resume/ats-score` → score, matched/missing keywords, format flags |
| **👤 Profile & Resume** | 3 tabs: profile form (PUT `/profile`), PDF upload (POST `/profile/resume`), GitHub sync (POST `/profile/links`) |

API calls use a helper:
```python
def api(method, path, **kwargs):
    with httpx.Client(timeout=60) as client:
        resp = getattr(client, method)(f"{API_URL}{path}", **kwargs)
        resp.raise_for_status()
        return resp.json(), None
```
Returns `(data, None)` on success, `(None, error_string)` on failure.

---

### Chrome Extension

**`chrome-extension/`** — Manifest V3

| File | Role |
|------|------|
| `manifest.json` | Declares permissions, content script injection targets, popup |
| `background.js` | Service worker. Handles `GET_PROFILE` message → fetches `http://localhost:8000/profile` → returns to popup |
| `content.js` | Injected into ATS form pages. `FIELD_MAP` array maps profile fields to CSS selectors (by `name`, `id`, `placeholder`, `aria-label`, Workday `data-automation-id`). Dispatches `input` + `change` events after fill so React/Angular frameworks register the value. |
| `popup.html` | Shows profile preview (name + email). "Autofill This Page" button. Results: filled vs not-found badges. |
| `popup.js` | On open: sends `GET_PROFILE` to background. On click: sends `TRIGGER_AUTOFILL` to active tab's content script. Renders results. |

**Supported sites**: Greenhouse, Lever, Workday, Wellfound (Angel.co). Extend by adding selectors to `FIELD_MAP` in `content.js`.

---

## Import / Wiring Map

```
backend/main.py
├── backend.database          → init_db()
├── backend.routers.email_gen → router
│   ├── backend.services.email_chain  → Chain
│   ├── backend.services.portfolio    → Portfolio
│   └── backend.services.utils        → clean_text
├── backend.routers.jobs      → router
│   ├── backend.models        → JobListing
│   ├── backend.schemas.job_listing   → JobListingOut, JobsResponse
│   ├── backend.services.utils        → classify_experience_level, classify_field_tags
│   └── backend.services.connectors.* → greenhouse, lever, adzuna, remotive, remoteok, unstop
├── backend.routers.resume    → router
│   ├── backend.models        → Resume
│   ├── backend.services.resume_parser → extract_text_from_pdf, structure_resume
│   └── backend.services.ats_scorer   → compute_ats_score
├── backend.routers.profile   → router
│   ├── backend.models        → Profile
│   └── backend.services.github_fetcher → upsert_github_projects
└── backend.routers.applications → router
    └── backend.models        → Application, JobListing

backend.database
└── backend.models.*          (only inside init_db() — deferred to avoid circular import)

backend.models.__init__
├── backend.models.user       → User
├── backend.models.resume     → Resume
├── backend.models.project    → Project
├── backend.models.job_listing → JobListing (→ relationship "Application")
├── backend.models.application → Application (→ relationship "JobListing")
└── backend.models.profile    → Profile

backend/alembic/env.py
├── backend.database          → Base
└── backend.models            → (imported for autogenerate; registers all tables)
```

**No circular imports at module level.** The only cross-reference between `database.py` and `models/` is inside the `init_db()` function body (deferred import), which runs only at startup after all modules are loaded.

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

```bash
# Required
GROQ_API_KEY=gsk_...           # Get free at console.groq.com

# Job sources (comma-separated company slugs from their board URLs)
GREENHOUSE_COMPANIES=stripe,notion,vercel,anthropic
LEVER_COMPANIES=figma,linear

# Optional — Adzuna (free at developer.adzuna.com)
ADZUNA_APP_ID=
ADZUNA_API_KEY=

# Optional — GitHub token (raises rate limit from 60 → 5000/hr)
GITHUB_TOKEN=

# Optional — DB URL (default: SQLite in project root)
DATABASE_URL=sqlite:///./jobsearch.db

# Optional — API URL for Streamlit (default: localhost:8000)
API_URL=http://localhost:8000
```

---

## Build & Run Locally

### Prerequisites

- Python 3.11+
- pip
- Google Chrome (for Chrome extension)

---

### Step 1 — Clone & create `.env`

```bash
git clone https://github.com/Sid-das-2023/cold-mail-generator-gen-ai
cd cold-mail-generator-gen-ai

cp .env.example .env
# Open .env and add your GROQ_API_KEY at minimum
```

---

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

If your organisation blocks some packages, install individually:
```bash
# Core LLM
pip install langchain langchain-community langchain-groq

# Backend
pip install fastapi "uvicorn[standard]" httpx python-multipart sqlalchemy alembic

# DB
pip install chromadb

# Resume parsing
pip install pdfplumber PyMuPDF

# Frontend
pip install streamlit pandas python-dotenv
```

---

### Step 3 — Create the database

Option A — Alembic (recommended, tracks schema history):
```bash
python -m alembic upgrade head
```

Option B — Direct (no migration history):
```bash
python -c "from backend.database import init_db; init_db()"
```

Both create `jobsearch.db` in the project root with all 6 tables.

---

### Step 4 — Start the FastAPI backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Verify it's running:
```bash
curl http://localhost:8000/health
# → {"status":"ok"}
```

Browse the auto-generated API docs:
```
http://localhost:8000/docs     (Swagger UI)
http://localhost:8000/redoc    (ReDoc)
```

---

### Step 5 — Start the Streamlit frontend

In a **second terminal**:
```bash
streamlit run frontend/streamlit_app.py
```

Opens at `http://localhost:8501`

---

### Step 6 — Load the original app (optional)

The original Streamlit app still works independently:
```bash
streamlit run app/main.py
```

---

### Step 7 — Install Chrome Extension

1. Open Chrome → go to `chrome://extensions`
2. Enable **Developer mode** (top right toggle)
3. Click **Load unpacked**
4. Select the `chrome-extension/` folder from the project root
5. Pin the extension for easy access

> The extension only works when the FastAPI backend is running on `localhost:8000`.

---

### Testing Each Feature

#### Cold Email Generator
1. Start backend + frontend
2. Open `http://localhost:8501`
3. Go to **📧 Cold Email Generator**
4. Enter your name, write a short pitch, paste a job URL (e.g. `https://jobs.nike.com/job/R-33460`)
5. Click **Generate Cold Emails**
6. Expect: 1+ generated emails appear as code blocks

#### Job Board + Fetch
1. Go to **💼 Job Board**
2. Add company slugs to `.env`:
   ```
   GREENHOUSE_COMPANIES=stripe,anthropic
   LEVER_COMPANIES=linear
   ```
3. Restart backend
4. Click **🔄 Refresh Jobs**
5. Expect: jobs appear from Greenhouse, Lever, Remotive, RemoteOK

#### ATS Checker
1. First upload your resume via **👤 Profile & Resume → Resume Upload** tab
2. Note the resume ID returned (e.g. `1`)
3. Go to **🎯 ATS Checker**
4. Set resume ID to `1`
5. Paste any job description
6. Click **Check ATS Score**
7. Expect: score 0–100, matched/missing keywords, explanation

#### Application Tracking
1. From Job Board, click **Save** on any job
2. Go to **📊 My Applications**
3. Change status dropdown → click **Update**
4. Expect: status persists after page reload

#### GitHub Sync
1. Go to **👤 Profile & Resume → GitHub Projects**
2. Enter your GitHub username
3. Click **Sync GitHub Projects**
4. Expect: repos appear; future cold emails will use GitHub project links

#### Chrome Extension Autofill
1. Keep backend running
2. Fill out your profile (name, email, phone, etc.)
3. Open any Workday or Wellfound job application form
4. Click the extension icon → **Autofill This Page**
5. Expect: name/email/phone/links filled; popup shows which fields were found

---

### Alembic — Managing Schema Changes

When you add or modify a model:

```bash
# Generate a new migration
python -m alembic revision --autogenerate -m "describe_change"

# Apply it
python -m alembic upgrade head

# Roll back one step
python -m alembic downgrade -1

# View current migration state
python -m alembic current
```

---

## Adding New Job Sources

1. Create `backend/services/connectors/mysite.py`:
```python
import logging, httpx
logger = logging.getLogger(__name__)

def fetch_jobs() -> list[dict]:
    jobs = []
    try:
        with httpx.Client(timeout=20) as client:
            resp = client.get("https://mysite.com/api/jobs")
            resp.raise_for_status()
            for item in resp.json().get("jobs", []):
                jobs.append({
                    "source_platform": "MySite",
                    "title": item["title"],
                    "company": item["company"],
                    "location": item.get("location"),
                    "description": item.get("description", ""),
                    "posted_at": None,       # parse to datetime if available
                    "apply_url": item["url"],
                    "remote": False,
                })
    except Exception as e:
        logger.warning(f"MySite fetch failed: {e}")
    return jobs
```

2. In `backend/routers/jobs.py`, add to the `sources` list:
```python
from backend.services.connectors import mysite
...
("MySite", lambda: mysite.fetch_jobs()),
```

That's all. The upsert, classification, and dedup logic handles the rest.

---

## Migrating to PostgreSQL

1. Install psycopg2:
   ```bash
   pip install psycopg2-binary
   ```

2. Update `.env`:
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/jobsearch
   ```

3. Run migrations:
   ```bash
   python -m alembic upgrade head
   ```

No model code changes required — all SQLAlchemy types used (`String`, `Text`, `Integer`, `Boolean`, `DateTime`, `JSON`) are portable.

> **PostgreSQL improvement**: The `field_tags` JSON filter in `jobs.py` currently uses `LIKE '%"tag"%'` for SQLite compatibility. With Postgres, replace with `JobListing.field_tags.contains([field_tag])` for proper JSONB array containment.

---

## Known Limitations

| Limitation | Notes |
|------------|-------|
| **No auth** | Single-user design. Profile is a singleton (first row in `profiles` table). Add OAuth or JWT before multi-user deployment. |
| **Unstop is unofficial** | Their internal API endpoint can change without notice. Wrapped in `try/except`. |
| **LinkedIn not scraped** | No programmatic access without official API partner status. LinkedIn URL stored as reference only. |
| **ChromaDB + FastAPI concurrency** | ChromaDB uses SQLite internally. Concurrent writes (e.g. email gen + GitHub sync simultaneously) may cause brief locks. Acceptable for single-user local use. |
| **ATS score is approximate** | Keyword overlap is a proxy. Real ATS systems vary widely. Use the score directionally, not as ground truth. |
| **Chrome extension is fragile** | ATS sites change their DOM. Selectors in `content.js` `FIELD_MAP` need periodic updates. |
| **Field tags filter (SQLite)** | Uses `LIKE '%"tag"%'` string match on JSON column. Works correctly; not suitable for high-volume production use. |
| **Groq rate limits** | Free tier has request/token limits. If you hit them, cold email generation or ATS LLM review will fail with a 429. Wait ~60s and retry. |
