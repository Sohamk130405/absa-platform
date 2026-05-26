# ABSA Platform — Automated Bank Statement Analysis

> **Financial Forensics & Anti-Money Laundering Intelligence Platform**
> Built for cybercrime investigators, AML analysts, banks, and law enforcement.

---

## 🧭 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Quick Start (Docker)](#quick-start-docker)
- [Local Development Setup](#local-development-setup)
- [Environment Variables](#environment-variables)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Development Roadmap](#development-roadmap)
- [Commands Reference](#commands-reference)

---

## Overview

ABSA Platform is a full-stack financial forensics system that:

- **Ingests** bank statements in PDF, scanned image, CSV, and Excel formats
- **Extracts** transactions using OCR (Tesseract + OpenCV) and PDF parsing (pdfplumber)
- **Standardizes** data from different banks into a canonical schema
- **Detects** fraud patterns: structuring, layering, rapid fund movement, circular flows
- **Visualizes** fund flow networks with Cytoscape.js
- **Scores** risk per transaction and per investigation (0–100)
- **Exports** evidence-ready PDF reports

---

## Architecture

```
┌─────────────┐   HTTP    ┌─────────────┐   SQL    ┌──────────────┐
│  Next.js 15 │ ────────► │   FastAPI   │ ───────► │  PostgreSQL  │
│  (port 3000)│           │  (port 8000)│          │  (port 5432) │
└─────────────┘           └──────┬──────┘          └──────────────┘
                                  │
                    ┌─────────────┼─────────────┐
                    ▼             ▼             ▼
              ┌──────────┐ ┌──────────┐ ┌──────────┐
              │  Celery  │ │  Redis   │ │  MinIO   │
              │  Worker  │ │  Queue   │ │  Storage │
              └──────────┘ └──────────┘ └──────────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
   OCR Pipeline  Fraud Det.  Graph Engine
   (Tesseract)  (Rules+ML)  (NetworkX)
```

**Nginx** acts as reverse proxy on port 80:
- `/api/*` → FastAPI backend
- `/*` → Next.js frontend

---

## Tech Stack

| Layer          | Technology                                      |
|----------------|-------------------------------------------------|
| Frontend       | Next.js 15, TypeScript, Tailwind CSS, ShadCN UI |
| Animations     | Framer Motion                                   |
| Charts         | Recharts                                        |
| Graph viz      | Cytoscape.js                                    |
| State          | Zustand                                         |
| Backend        | FastAPI (Python 3.11)                           |
| Database       | PostgreSQL 16 + SQLAlchemy 2 (async)            |
| Migrations     | Alembic                                         |
| Task queue     | Celery + Redis                                  |
| Object storage | MinIO (S3-compatible)                           |
| OCR            | Tesseract 5 + OpenCV + pdfplumber               |
| ML             | scikit-learn (Isolation Forest)                 |
| Graph analysis | NetworkX                                        |
| Reports        | ReportLab                                       |
| Auth           | JWT (access + refresh tokens)                   |
| Proxy          | Nginx                                           |
| Container      | Docker + docker-compose                         |

---

## Quick Start (Docker)

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) ≥ 24
- [Docker Compose](https://docs.docker.com/compose/install/) ≥ 2.20
- 4 GB RAM available for containers

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/your-org/absa-platform.git
cd absa-platform

# 2. Copy environment file (review and edit as needed)
cp .env.example .env

# 3. Build and start all services
docker-compose up --build

# 4. Access the platform
#    Frontend:        http://localhost
#    API Docs:        http://localhost/api/v1/docs
#    MinIO Console:   http://localhost:9001  (minioadmin / minioadmin)
```

> **First run** takes ~5 minutes to build images (OCR dependencies are large).
> Subsequent starts: `docker-compose up` (no `--build`).

### Register your first account

Navigate to `http://localhost/auth/register` and create an account.

---

## Local Development Setup

For faster iteration, run services in Docker but the app locally.

### 1. Start infrastructure only

```bash
docker-compose up postgres redis minio -d
```

### 2. Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure env
cp ../.env.example .env
# Edit .env: set POSTGRES_HOST=localhost, REDIS_URL=redis://localhost:6379/0

# Run Alembic migrations
alembic upgrade head

# Start FastAPI dev server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# In a separate terminal: start Celery worker
celery -A app.workers.celery_app worker --loglevel=info
```

### 3. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local

# Start dev server
npm run dev
# → http://localhost:3000
```

---

## Environment Variables

Copy `.env.example` to `.env` and configure:

| Variable                    | Description                                  | Default                |
|-----------------------------|----------------------------------------------|------------------------|
| `SECRET_KEY`                | JWT signing key (change in production!)      | demo-key               |
| `POSTGRES_USER`             | PostgreSQL username                          | absa_user              |
| `POSTGRES_PASSWORD`         | PostgreSQL password                          | absa_password          |
| `POSTGRES_DB`               | Database name                                | absa_db                |
| `POSTGRES_HOST`             | DB host (use `postgres` in Docker)           | localhost              |
| `DATABASE_URL`              | Async SQLAlchemy URL                         | auto-constructed       |
| `DATABASE_URL_SYNC`         | Sync URL for Alembic                         | auto-constructed       |
| `REDIS_URL`                 | Redis connection URL                         | redis://redis:6379/0   |
| `MINIO_ROOT_USER`           | MinIO admin user                             | minioadmin             |
| `MINIO_ROOT_PASSWORD`       | MinIO admin password                         | minioadmin             |
| `MINIO_BUCKET`              | Storage bucket name                          | absa-uploads           |
| `NEXT_PUBLIC_API_URL`       | Frontend API base URL                        | http://localhost:8000  |
| `BACKEND_CORS_ORIGINS`      | Allowed CORS origins (JSON array)            | ["http://localhost:3000"] |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT access token expiry                    | 30                     |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiry                         | 7                      |

---

## Project Structure

```
absa-platform/
├── .env.example              # Environment template
├── docker-compose.yml        # Full stack orchestration
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       └── 0001_initial.py
│   └── app/
│       ├── main.py           # FastAPI application
│       ├── core/
│       │   ├── config.py     # Settings (pydantic-settings)
│       │   ├── database.py   # SQLAlchemy async engine
│       │   ├── security.py   # JWT + password hashing
│       │   └── dependencies.py # Auth DI
│       ├── api/v1/
│       │   ├── router.py
│       │   ├── auth.py       # Register / Login / Refresh / Me
│       │   ├── investigations.py
│       │   ├── upload.py
│       │   ├── transactions.py
│       │   ├── accounts.py
│       │   ├── alerts.py
│       │   ├── graph.py
│       │   └── reports.py
│       ├── models/           # SQLAlchemy ORM models
│       ├── schemas/          # Pydantic I/O schemas
│       ├── services/
│       │   ├── ingestion/
│       │   │   ├── format_detector.py
│       │   │   └── pdf_parser.py
│       │   ├── standardization/
│       │   │   └── normalizer.py
│       │   ├── fraud_detection/
│       │   │   ├── rule_engine.py  # 5 fraud rules
│       │   │   └── risk_scorer.py
│       │   └── graph/
│       │       └── builder.py     # NetworkX + Cytoscape export
│       └── workers/
│           ├── celery_app.py
│           └── tasks/process_upload.py
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json          # All npm dependencies
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   ├── components.json       # ShadCN config
│   ├── app/
│   │   ├── globals.css       # CSS variables + Tailwind
│   │   ├── layout.tsx        # Root layout
│   │   ├── page.tsx          # → redirects to /dashboard
│   │   ├── auth/
│   │   │   ├── login/page.tsx
│   │   │   └── register/page.tsx
│   │   └── dashboard/
│   │       ├── layout.tsx    # Sidebar + nav
│   │       ├── page.tsx      # Overview
│   │       ├── investigations/
│   │       │   ├── page.tsx  # Investigation list + create modal
│   │       │   └── [id]/page.tsx  # Detail with tabs
│   │       ├── upload/page.tsx    # Drag-and-drop uploader
│   │       ├── alerts/page.tsx    # Alert feed
│   │       └── search/page.tsx    # NL search
│   ├── components/
│   │   ├── providers/ThemeProvider.tsx
│   │   └── ui/               # ShadCN + custom primitives
│   ├── hooks/
│   │   ├── useInvestigation.ts
│   │   ├── useGraphData.ts
│   │   └── use-toast.ts
│   ├── lib/
│   │   ├── api-client.ts     # Axios + auto token refresh
│   │   └── utils.ts          # cn, risk colors, formatters
│   ├── store/
│   │   ├── auth.ts           # Zustand auth store (persisted)
│   │   └── investigation.ts
│   └── types/
│       └── index.ts          # All TypeScript interfaces
│
└── docker/
    ├── nginx/
    │   ├── Dockerfile
    │   └── nginx.conf
    └── postgres/
        └── init.sql
```

---

## API Documentation

When the backend is running, interactive API docs are available at:

- **Swagger UI**: `http://localhost:8000/api/v1/docs`
- **ReDoc**: `http://localhost:8000/api/v1/redoc`

### Key Endpoints

```
POST   /api/v1/auth/register          Register new user
POST   /api/v1/auth/login             Login → returns JWT tokens
POST   /api/v1/auth/refresh           Refresh access token
GET    /api/v1/auth/me                Current user profile

GET    /api/v1/investigations         List investigations
POST   /api/v1/investigations         Create investigation
GET    /api/v1/investigations/{id}    Get investigation detail
PATCH  /api/v1/investigations/{id}    Update investigation
DELETE /api/v1/investigations/{id}    Delete investigation

POST   /api/v1/upload                 Upload bank statement file

GET    /api/v1/investigations/{id}/transactions  List transactions
GET    /api/v1/investigations/{id}/graph         Fund flow graph (Cytoscape JSON)
GET    /api/v1/investigations/{id}/alerts        Fraud alerts

POST   /api/v1/investigations/{id}/report        Generate PDF report
GET    /api/v1/reports/{id}/download             Download PDF
```

---

## Development Roadmap

| Phase | Features | Status |
|-------|----------|--------|
| 1 | Foundation: Docker, DB, Auth, migrations | ✅ Complete |
| 2 | Ingestion: PDF parser, OCR, CSV/Excel | 🔨 Next |
| 3 | Fraud detection: rules + ML anomaly | 🔨 Next |
| 4 | Graph: NetworkX + Cytoscape.js rendering | 🔨 Next |
| 5 | Dashboard: charts, timeline, stat cards | 🔨 Next |
| 6 | Advanced: NL query, relationship analysis | 📋 Planned |
| 7 | Reports: ReportLab PDF export | 📋 Planned |

---

## Commands Reference

```bash
# ── Docker ────────────────────────────────────────────────────────────────────

docker-compose up --build            # First run (builds images)
docker-compose up                    # Start all services
docker-compose up -d                 # Start in background
docker-compose down                  # Stop all services
docker-compose down -v               # Stop and remove volumes
docker-compose logs -f backend       # Tail backend logs
docker-compose logs -f frontend      # Tail frontend logs
docker-compose ps                    # Check service status
docker-compose restart backend       # Restart one service

# ── Database migrations ───────────────────────────────────────────────────────

# Inside backend/ with venv activated:
alembic upgrade head                 # Apply all migrations
alembic downgrade -1                 # Roll back one migration
alembic revision --autogenerate -m "add column"  # Generate migration
alembic current                      # Show current revision
alembic history                      # Show migration history

# ── Backend ───────────────────────────────────────────────────────────────────

uvicorn app.main:app --reload        # Dev server with hot reload
celery -A app.workers.celery_app worker --loglevel=info  # Task worker
celery -A app.workers.celery_app flower                  # Monitoring UI

# ── Frontend ──────────────────────────────────────────────────────────────────

npm run dev                          # Dev server (port 3000)
npm run build                        # Production build
npm run type-check                   # TypeScript type checking
npm run lint                         # ESLint

# ── Database (direct access) ──────────────────────────────────────────────────

# Connect to Postgres inside Docker:
docker-compose exec postgres psql -U absa_user -d absa_db

# Dump database:
docker-compose exec postgres pg_dump -U absa_user absa_db > backup.sql
```

---

## Default Credentials

After running `docker-compose up`, register at `http://localhost/auth/register`.

For demo purposes you can seed an admin user:

```bash
docker-compose exec backend python -c "
from app.core.security import get_password_hash
print(get_password_hash('admin123'))
"
# Then INSERT INTO users via psql
```

---

## Security Notes for Production

1. **Change `SECRET_KEY`** to a random 64-character string
2. **Change all passwords** in `.env`
3. Enable HTTPS in nginx (add SSL certificates)
4. Set `APP_ENV=production` to disable SQL echo
5. Restrict `BACKEND_CORS_ORIGINS` to your domain
6. Enable PostgreSQL SSL connections
7. Use Docker secrets or a vault for credentials

---

## License

MIT — built for the ABSA Hackathon.
