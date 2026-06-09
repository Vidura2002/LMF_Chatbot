# Lanka Milk Foods AI Platform — Setup Guide

## Prerequisites
- Docker Desktop (for ChromaDB container)
- Node.js 20+
- Python 3.11+
- Neon PostgreSQL account (already provisioned)

## Local Development (Recommended)

> This setup runs the **AI service locally** (with hot-reload for fast iteration),
> **ChromaDB in Docker**, and uses **Neon cloud PostgreSQL** (no local database needed).

### 1. Configure environment variables
```bash
# AI Service
cp ai-service/.env.example ai-service/.env
# Edit ai-service/.env — add your GROQ_API_KEY and Neon DATABASE_URL

# Backend
cp backend/.env.example backend/.env
# Edit backend/.env — set JWT_SECRET and Neon DB credentials
```

### 2. Quick Start (one command)
```bash
# Windows — double-click or run:
start-dev.bat
```

This starts:
- ChromaDB in Docker (port 8001)
- Python AI Service locally with `--reload` (port 8000)
- NestJS Backend locally (port 3001)
- React Frontend via Vite (port 3000)
- PostgreSQL via Neon Cloud (no local setup needed)

### 3. Manual Start (step by step)

**Terminal 1 — ChromaDB (Docker):**
```bash
docker-compose -f docker-compose.dev.yml up -d
```

**Terminal 2 — AI Service (Python):**
```bash
cd ai-service
python -m venv .venv
.venv\Scripts\activate       # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Terminal 3 — Backend (NestJS):**
```bash
cd backend
npm install
npm run start:dev
```

**Terminal 4 — Frontend (React/Vite):**
```bash
cd frontend
npm install
npm run dev
```

### 4. Ingest RAG documents (one-time setup)
```bash
cd ai-service
.venv\Scripts\activate
python -m app.rag.ingest
```

### 5. Access the application
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:3001/api/docs
- **AI Service Docs**: http://localhost:8000/docs
- **ChromaDB**: http://localhost:8001

### 6. Stop services
```bash
# Close each terminal window, then stop ChromaDB:
docker-compose -f docker-compose.dev.yml down
```

### Demo Login Credentials (password: `Password123!`)
| Email | Role |
|-------|------|
| admin@lankamlk.lk | Admin |
| manager@lankamlk.lk | Manager |
| analyst@lankamlk.lk | Analyst |
| viewer@lankamlk.lk | Viewer |

---

## Full Docker Deployment (Production / Demo)

### 1. Start all services in Docker
```bash
docker-compose up --build
```

This starts everything in containers: ChromaDB, AI Service, Backend, Frontend, Nginx.

### 2. Ingest RAG documents
```bash
docker-compose exec ai-service python -m app.rag.ingest
```

---

### Database
```bash
psql -U postgres
CREATE DATABASE lmf_inventory;
\c lmf_inventory
\i database/schema.sql
\i database/seeds/seed_data.sql
```

### AI Service
```bash
cd ai-service
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit with your keys
python -m app.rag.ingest    # load knowledge base into ChromaDB
uvicorn app.main:app --reload --port 8000
```

### Backend
```bash
cd backend
npm install
cp .env.example .env        # edit with your settings
npm run start:dev
```

### Frontend
```bash
cd frontend
npm install
npm run dev                  # runs on http://localhost:3000
```

---

## Environment Variables Reference

### ai-service/.env
| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google AI Studio API key (required) |
| `DATABASE_URL` | PostgreSQL connection string |
| `CHROMA_HOST` | ChromaDB host |
| `API_SECRET_KEY` | Shared secret with NestJS gateway |

### backend/.env
| Variable | Description |
|----------|-------------|
| `JWT_SECRET` | Min 32 char random string |
| `AI_SERVICE_URL` | Python AI service base URL |
| `AI_SERVICE_API_KEY` | Must match AI service `API_SECRET_KEY` |
| `DB_*` | PostgreSQL connection details |

---

## Re-ingest Knowledge Base Documents

Add new `.txt` or `.json` files to:
- `ai-service/knowledge_base/policies/` — Inventory policies
- `ai-service/knowledge_base/sops/` — Standard operating procedures
- `ai-service/knowledge_base/quality/` — Quality standards
- `ai-service/knowledge_base/logistics/` — Logistics guidelines

Then run:
```bash
python -m app.rag.ingest --force   # --force re-ingests all files
```
