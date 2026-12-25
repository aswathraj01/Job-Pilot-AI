# Job-Pilot AI 🚀

> **AI-powered job application tracker** — collect job opportunities, extract available details with Gemini, track your pipeline, and compare requirements to your résumé. Extraction and match scores are estimates, not employer ATS decisions.

[![Backend CI](https://github.com/aswathraj01/Job-Pilot-AI/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/aswathraj01/Job-Pilot-AI/actions/workflows/backend-ci.yml)
[![Frontend CI](https://github.com/aswathraj01/Job-Pilot-AI/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/aswathraj01/Job-Pilot-AI/actions/workflows/frontend-ci.yml)

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🤖 **AI Job Extraction** | Paste a URL → A configured Gemini model extracts available title, company, salary, skills, benefits, and more |
| 📊 **Pipeline Tracking** | 8-stage status pipeline from Saved → Offer with analytics |
| 📈 **Analytics Dashboard** | Funnel, timeline chart, top skills demand, company breakdown |
| 📄 **Resume Matching** | Upload PDF/DOCX → AI scores every job 0–100 with gap analysis |
| 📧 **Gmail Sync** | OAuth2 integration links recruiter emails to your tracked jobs |
| 🔔 **Reminders** | Set reminders per job — emails sent automatically |
| 🔌 **Chrome Extension** | One-click save from LinkedIn, Indeed, Greenhouse, Lever, Workday |
| 🔐 **JWT RS256 Auth** | Secure access + refresh token rotation with Redis blacklisting |

---

## 🏗️ Architecture

```
Flutter Web → Nginx → FastAPI (Python 3.12)
                         ├── PostgreSQL 16
                         ├── Redis 7 (cache + Celery queue)
                         └── Celery Workers (scrape + LLM + email sync)
```

---

## 🚀 Setup and development

### Prerequisites
- Docker & Docker Compose
- Google Gemini API key ([get one free](https://makersuite.google.com/app/apikey))
- OpenSSL (for RSA key generation)

### 1. Clone & Configure

```bash
git clone https://github.com/aswathraj01/Job-Pilot-AI.git
cd Job-Pilot-AI
cp backend/.env.example backend/.env
```

Edit `backend/.env` with your values:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
POSTGRES_PASSWORD=your_strong_password
```

### 2. Generate RSA Keys for JWT

```bash
mkdir -p backend/keys
openssl genrsa -out backend/keys/private.pem 2048
openssl rsa -in backend/keys/private.pem -pubout -out backend/keys/public.pem
```

### 3. Choose your runtime

The Docker Compose configuration is an **unfinished deployment example**: its relative backend paths need adjustment for the `docker/` directory, and its frontend volume needs a Flutter web build. Do not treat it as a verified one-command install. The deployment script also targets external cloud services and is not needed for local testing.

For local development use PostgreSQL and Redis instances you control, set `DATABASE_URL` to a local PostgreSQL URL (asyncpg driver) and set the Redis/Celery URLs in `backend/.env`. Replace all example credentials and never commit the environment file or RSA keys. Gmail and SMTP integrations are optional; do not connect real accounts until you intend to use them.

### 4. Service ports (when running)

| Service | URL |
|---------|-----|
| **Flutter Web (Docker configuration)** | http://localhost:3000 |
| **API Docs** | http://localhost:8000/api/docs |
| **Flower (Celery Monitor)** | http://localhost:5555 |

---

## 💻 Local Development

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt aiosqlite
playwright install chromium

# Start PostgreSQL and Redis first, then apply migrations
# Export DATABASE_URL from your local configuration before running Alembic.
alembic upgrade head
uvicorn app.main:app --reload

# Run Celery worker (separate terminal)
celery -A app.tasks.celery_app worker --loglevel=info

# Run tests
pytest --cov=app -v
```

### Frontend

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

### Chrome Extension

1. Open Chrome → `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked** → select `chrome_extension/` folder
4. Extension appears in toolbar — log in via the popup

---

## 📁 Project Structure

```
Job-Pilot-AI/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── api/               # Route handlers (auth, jobs, analytics, resume, email)
│   │   ├── core/              # Config, security, logging, WebSocket manager
│   │   ├── db/                # SQLAlchemy models + session
│   │   ├── schemas/           # Pydantic v2 request/response models
│   │   ├── services/          # Business logic (scraper, extractor, matcher, analytics, email)
│   │   └── tasks/             # Celery async tasks (job processing, reminders, email sync)
│   ├── migrations/            # Alembic migrations
│   └── tests/                 # pytest test suite
│
├── frontend/                   # Flutter Web
│   └── lib/
│       ├── core/              # Theme, router, network client, storage
│       ├── features/
│       │   ├── auth/          # Login, register, JWT provider
│       │   ├── jobs/          # Job list, detail, add job
│       │   ├── dashboard/     # Analytics charts
│       │   ├── resume/        # Upload + match view
│       │   └── settings/      # Gmail connect, profile
│       └── shared/            # Reusable widgets, theme tokens
│
├── chrome_extension/           # Manifest V3
│   ├── background/            # Service worker
│   ├── content/               # Inject floating save button
│   └── popup/                 # Extension popup UI
│
├── docker/                     # Docker Compose + Nginx configs
└── .github/workflows/          # CI/CD pipelines
```

---

## 🔌 API Reference

Full interactive docs at: `http://localhost:8000/api/docs`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/register` | POST | Create account |
| `/api/v1/auth/login` | POST | Get JWT tokens |
| `/api/v1/jobs/` | POST | Add job by URL (async AI extraction) |
| `/api/v1/jobs/` | GET | List jobs with filters |
| `/api/v1/jobs/{id}` | GET | Full job detail |
| `/api/v1/jobs/{id}/ws` | WebSocket | Real-time processing status |
| `/api/v1/analytics/` | GET | Full analytics dashboard data |
| `/api/v1/resume/upload` | POST | Upload PDF/DOCX resume |
| `/api/v1/resume/match/{job_id}` | POST | Run AI match scoring |
| `/api/v1/email/connect` | GET | Gmail OAuth2 URL |

---

## 🧭 Extraction outcomes

- A saved job with extractable fields completes normally. Confidence is a heuristic fraction of populated key fields, not an accuracy guarantee.
- With zero extractable key fields, the job and source text remain saved for manual review; the worker reports extraction failure rather than success.
- Raw model responses are not written to job details by the worker; status messages omit provider error text. This does not remove records saved by previous versions.

## 🧪 Testing

```bash
# Backend (≥70% coverage required)
cd backend && pytest --cov=app --cov-report=term-missing -v

# Focused backend extraction tests (uses mocked provider calls)
# From backend/ with dependencies installed:
GOOGLE_API_KEY=synthetic-test-key python -m pytest --noconftest -o addopts='' tests/test_extractor.py tests/test_job_tasks.py -q

# Frontend: run from frontend/ after Flutter platform scaffolding is available
flutter analyze
```

---

## 🌐 Environment Variables

See `backend/.env.example` for the full reference. Key variables:

| Variable | Description |
|----------|-------------|
| `GOOGLE_API_KEY` | Gemini API key |
| `DATABASE_URL` | PostgreSQL async connection string |
| `REDIS_URL` | Redis connection URL |
| `JWT_PRIVATE_KEY_PATH` | Path to RSA private key (.pem) |
| `GOOGLE_CLIENT_ID` | Gmail OAuth2 client ID |
| `SMTP_USER` / `SMTP_PASSWORD` | Email sender credentials |

---

## 📜 License

No license file is currently included. Contact the repository owner before redistribution or reuse.

---

<div align="center">
Built with ❤️ using FastAPI, Flutter, PostgreSQL, Redis, and Gemini AI
</div>
