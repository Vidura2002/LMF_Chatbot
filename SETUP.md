# Lanka Milk Foods AI Platform — Setup Guide

## Prerequisites
- Docker Desktop (recommended) OR:
  - Node.js 20+, Python 3.11+, PostgreSQL 15+, ChromaDB

## Quick Start (Docker — Recommended)

### 1. Configure environment variables
```bash
# AI Service
cp ai-service/.env.example ai-service/.env
# Edit ai-service/.env — add your GEMINI_API_KEY

# Backend
cp backend/.env.example backend/.env
# Edit backend/.env — set JWT_SECRET and other values
```

### 2. Start all services
```bash
docker-compose up --build
```

This starts:
- PostgreSQL (port 5432) — with schema + seed data loaded automatically
- ChromaDB (port 8001)
- Python AI Service (port 8000)
- NestJS Backend (port 3001)
- React Frontend (port 3000)
- Nginx reverse proxy (port 80)

### 3. Ingest RAG documents (one-time setup)
```bash
docker-compose exec ai-service python -m app.rag.ingest
```

### 4. Access the application
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:3001/api/docs
- **AI Service Docs**: http://localhost:8000/docs

### Demo Login Credentials (password: `Password123!`)
| Email | Role |
|-------|------|
| admin@lankamlk.lk | Admin |
| manager@lankamlk.lk | Manager |
| analyst@lankamlk.lk | Analyst |
| viewer@lankamlk.lk | Viewer |

---

## Manual Setup (Without Docker)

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
