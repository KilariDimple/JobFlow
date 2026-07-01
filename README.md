<p align="center">
  <h1 align="center">🚀 JobFlow</h1>
  <p align="center">
    <strong>AI-Powered Job Search Platform</strong>
    <br/>
    Find jobs, track applications, score your resume, and send cold emails — all from one place.
  </p>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#api-keys-required">API Keys</a> •
  <a href="#project-structure">Structure</a> •
  <a href="#api-docs">API Docs</a>
</p>

---

## Features

| Feature | Description |
|---------|-------------|
| 📋 **Multi-Source Job Board** | Aggregates jobs from Greenhouse, Lever, Remotive, RemoteOK, Adzuna, and Unstop into a single searchable feed with smart filters (recency, experience, field, remote) |
| 📧 **AI Cold Email Generator** | Paste any job URL → LLM extracts job details → matches your portfolio via ChromaDB → generates personalized cold emails |
| 🎯 **ATS Resume Scorer** | Upload PDF resume + paste job description → get a 0–100 ATS score with matched/missing keywords and format flags |
| 📊 **Application Tracker** | Save jobs, track status (Saved → Applied → Interviewing → Offer/Rejected), and add notes |
| 👤 **Profile & Resume** | Store your info once — auto-populates cold emails and ATS checks |
| 🐙 **GitHub Project Sync** | Pulls public repos into ChromaDB vector store — cold emails automatically reference relevant projects |
| 🔌 **Chrome Extension** | Autofills Workday, Wellfound, Greenhouse, and Lever application forms using your saved profile |
| 📄 **Resume PDF Upload** | PDF → pdfplumber text extraction → LLM structures into JSON (skills, experience, education) |
| 🔍 **LangChain RAG Pipeline** | ChromaDB vector search matches your portfolio to job requirements for contextual email generation |
| 📚 **Swagger API Docs** | Full interactive API documentation at `/docs` with all 11 endpoints |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | FastAPI, SQLAlchemy, SQLite (Postgres-ready) |
| **LLM** | Groq (`llama-3.3-70b-versatile`) via LangChain |
| **Vector Search** | ChromaDB |
| **Frontend** | Streamlit |
| **Resume Parsing** | pdfplumber, PyMuPDF |
| **Job Sources** | Greenhouse, Lever, Remotive, RemoteOK, Adzuna, Unstop |
| **Chrome Extension** | Manifest V3 |

---

## API Keys Required

| Key | Required? | Free? | Where to Get It | Purpose |
|-----|-----------|-------|-----------------|---------|
| `GROQ_API_KEY` | ✅ **Yes** | ✅ Free | [console.groq.com/keys](https://console.groq.com/keys) | Powers all LLM features (cold emails, resume parsing, ATS scoring) |
| `GITHUB_TOKEN` | ❌ Optional | ✅ Free | [github.com/settings/tokens](https://github.com/settings/tokens) | Increases GitHub API rate limit from 60 → 5000 req/hr |
| `ADZUNA_APP_ID` + `ADZUNA_API_KEY` | ❌ Optional | ✅ Free | [developer.adzuna.com](https://developer.adzuna.com) | Enables Adzuna job source |
| `GREENHOUSE_COMPANIES` | ❌ Optional | ✅ Free | No signup needed | Comma-separated slugs from `boards.greenhouse.io/{slug}` |
| `LEVER_COMPANIES` | ❌ Optional | ✅ Free | No signup needed | Comma-separated slugs from `jobs.lever.co/{slug}` |

> **Only `GROQ_API_KEY` is required.** Everything else works with free public APIs that need no authentication.

---

## Quick Start

### Prerequisites

- **Python 3.11+** (tested with 3.12, 3.13)
- **pip**
- **Google Chrome** (for Chrome extension, optional)

### 1. Clone and Install

```bash
git clone https://github.com/your-username/jobflow.git
cd jobflow

# Create virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the template
cp .env.example .env      # macOS/Linux
copy .env.example .env     # Windows
```

Edit `.env` and add your **Groq API key** (minimum required):

```env
GROQ_API_KEY=gsk_your_key_here
```

### 3. Initialize Database

```bash
# Option A: Using Alembic (recommended — tracks schema history)
python -m alembic upgrade head

# Option B: Direct creation (no migration history)
python -c "from backend.database import init_db; init_db()"
```

### 4. Start the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Verify: [http://localhost:8000/health](http://localhost:8000/health) → `{"status": "ok"}`

### 5. Start the Frontend

In a **second terminal**:

```bash
streamlit run frontend/streamlit_app.py
```

Open [http://localhost:8501](http://localhost:8501) 🎉

### 6. (Optional) Docker

```bash
docker-compose up --build
```

Backend: `http://localhost:8000` | Frontend: `http://localhost:8501`

---

## Chrome Extension Setup

1. Go to `chrome://extensions` in Chrome
2. Enable **Developer mode** (top right)
3. Click **Load unpacked** → select the `chrome-extension/` folder
4. Keep the backend running at `localhost:8000`
5. Open any job application form → click extension → **Autofill This Page**

**Supported sites:** Greenhouse, Lever, Workday, Wellfound (Angel.co)

---

## Project Structure

```
jobflow/
├── backend/
│   ├── main.py                  # FastAPI entry point with lifespan management
│   ├── database.py              # SQLAlchemy engine, session, init_db()
│   ├── models/                  # ORM models (SQLAlchemy 2.0 Mapped style)
│   │   ├── user.py              # User (placeholder, no auth)
│   │   ├── resume.py            # Resume (uploaded PDFs)
│   │   ├── project.py           # Project (CSV + GitHub repos)
│   │   ├── job_listing.py       # JobListing (all fetched jobs)
│   │   ├── application.py       # Application (job tracking)
│   │   └── profile.py           # Profile (single-user profile)
│   ├── routers/                 # API route handlers
│   │   ├── email_gen.py         # POST /generate-email
│   │   ├── jobs.py              # GET /jobs, POST /jobs/refresh
│   │   ├── resume.py            # POST /profile/resume, ATS scoring
│   │   ├── profile.py           # GET/PUT /profile, GitHub sync
│   │   └── applications.py     # CRUD /applications
│   ├── services/                # Business logic
│   │   ├── email_chain.py       # LLM email generation (Groq)
│   │   ├── ats_scorer.py        # Hybrid ATS scoring (rule + LLM)
│   │   ├── resume_parser.py     # PDF parsing + LLM structuring
│   │   ├── portfolio.py         # ChromaDB vector search
│   │   ├── github_fetcher.py    # GitHub API integration
│   │   ├── utils.py             # Text cleaning, classifiers
│   │   └── connectors/          # Job source integrations
│   │       ├── greenhouse.py    # Greenhouse public board API
│   │       ├── lever.py         # Lever public postings API
│   │       ├── adzuna.py        # Adzuna (requires API key)
│   │       ├── remotive.py      # Remotive remote jobs
│   │       ├── remoteok.py      # RemoteOK
│   │       └── unstop.py        # Unstop (unofficial)
│   ├── schemas/                 # Pydantic I/O schemas
│   └── alembic/                 # Database migrations
├── frontend/
│   └── streamlit_app.py         # Full multi-page Streamlit UI
├── chrome-extension/            # Manifest V3 Chrome extension
├── app/resource/                # Portfolio CSV data
├── .env.example                 # Environment template
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Container image
├── docker-compose.yml           # Multi-service deployment
└── alembic.ini                  # Migration config
```

---

## API Documentation

With the backend running, visit:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/generate-email` | Generate cold emails from job URL |
| `GET` | `/jobs` | Paginated job listing with filters |
| `POST` | `/jobs/refresh` | Fetch jobs from all sources |
| `GET` | `/profile` | Get user profile |
| `PUT` | `/profile` | Update user profile |
| `POST` | `/profile/links` | Save links + trigger GitHub sync |
| `POST` | `/profile/resume` | Upload and parse PDF resume |
| `GET` | `/profile/resume/{id}` | Get parsed resume by ID |
| `POST` | `/profile/resume/ats-score` | Calculate ATS score |
| `POST` | `/applications` | Save/update application |
| `GET` | `/applications` | List applications (filterable) |
| `PATCH` | `/applications/{id}` | Update application status/notes |

---

## Feature Testing Checklist

| # | Feature | How to Test | Status |
|---|---------|-------------|--------|
| 1 | **FastAPI Backend** | `GET /health` → `{"status": "ok"}` | ✅ Working |
| 2 | **Multi-Source Job Search** | `POST /jobs/refresh` → fetches from 6 sources | ✅ Working |
| 3 | **Job Board Filters** | `GET /jobs?search=python&remote=true&experience_level=Senior` | ✅ Working |
| 4 | **Streamlit Frontend** | All 5 pages load and interact with backend | ✅ Working |
| 5 | **Profile Management** | `PUT /profile` saves and persists | ✅ Working |
| 6 | **Application Tracking** | Save → update status → list with filters | ✅ Working |
| 7 | **GitHub Portfolio Sync** | `POST /profile/links` with username | ✅ Working |
| 8 | **ChromaDB Vector DB** | Portfolio loads from CSV/DB, queries by skills | ✅ Working |
| 9 | **Resume PDF Upload** | Upload PDF → extract text → LLM parse | ✅ Working* |
| 10 | **Resume Parsing** | Returns structured JSON (skills, experience, etc.) | ✅ Working* |
| 11 | **ATS Resume Scoring** | Rule-based + LLM hybrid scoring | ✅ Working* |
| 12 | **Cold Email Generation** | Scrape URL → extract jobs → generate emails | ✅ Working* |
| 13 | **LangChain RAG Pipeline** | Portfolio matching via ChromaDB embeddings | ✅ Working |
| 14 | **Groq LLM Integration** | All LLM calls use Groq free tier | ✅ Working* |
| 15 | **Swagger API Docs** | `/docs` shows all 13 endpoints | ✅ Working |
| 16 | **Chrome Extension** | Manifest V3, autofill logic complete | ✅ Working |

> *Features marked with `*` require a valid `GROQ_API_KEY` to function.

---

## Known Limitations

| Limitation | Notes |
|------------|-------|
| **No auth** | Single-user design. Add OAuth/JWT before multi-user deployment. |
| **Unstop is unofficial** | Their internal API can change. Wrapped in try/except. |
| **LinkedIn not scraped** | No programmatic access. Stored as reference URL only. |
| **Groq rate limits** | Free tier has request limits. Wait ~60s on 429 errors. |
| **ATS score is approximate** | Keyword overlap is a proxy. Real ATS systems vary. |
| **Chrome extension is fragile** | ATS sites change DOM. Selectors need periodic updates. |
| **SQLite for dev** | Swap to PostgreSQL for production (just change `DATABASE_URL`). |

---

## Migrating to PostgreSQL

```bash
pip install psycopg2-binary
```

Update `.env`:
```env
DATABASE_URL=postgresql://user:password@localhost:5432/jobsearch
```

Run migrations:
```bash
python -m alembic upgrade head
```

No model code changes required.

---

## License

MIT

---

<p align="center">
  Built with ❤️ using FastAPI, LangChain, Groq, ChromaDB, and Streamlit
</p>