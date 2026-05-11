# Lanka Milk Foods — AI Inventory Intelligence Platform
## Enterprise Architecture Documentation

---

## 1. System Overview

This platform is a production-grade AI-powered inventory and supply chain intelligence system built
for Lanka Milk Foods, a Sri Lankan dairy manufacturing company. It enables natural-language querying
of inventory data, warehouse insights, expiry monitoring, and supply chain document retrieval.

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          REACT FRONTEND                             │
│   Chat UI │ Inventory Dashboard │ Analytics │ Alert Center          │
└─────────────────────────┬───────────────────────────────────────────┘
                          │ HTTPS / REST + SSE
┌─────────────────────────▼───────────────────────────────────────────┐
│                    NODE.JS API GATEWAY (NestJS)                     │
│   JWT Auth │ RBAC Guards │ Rate Limiting │ Request Validation       │
│   Inventory Module │ Chat Module │ Analytics Module │ Auth Module   │
└──────────────┬──────────────────────────────┬───────────────────────┘
               │ Internal HTTP                │ Direct SQL (TypeORM)
┌──────────────▼──────────────────┐  ┌────────▼───────────────────────┐
│   PYTHON AI SERVICE (FastAPI)   │  │     POSTGRESQL DATABASE         │
│                                 │  │   Products │ Inventory          │
│  ┌──────────────────────────┐   │  │   Warehouses │ Suppliers        │
│  │   LANGGRAPH WORKFLOW     │   │  │   Stock Movements               │
│  │                          │   │  │   Expiry Tracking               │
│  │  Input → Intent Detect   │   │  │   Procurement Orders            │
│  │  → Source Detect         │   │  │   Shipment Tracking             │
│  │  → Route Decision        │   │  └────────────────────────────────┘
│  │  → DB Retrieve           │   │
│  │    OR Vector Retrieve    │   │  ┌────────────────────────────────┐
│  │    OR Hybrid Retrieve    │   │  │    CHROMADB VECTOR DATABASE    │
│  │  → Context Build         │   │  │   SOPs │ Policies              │
│  │  → Gemini 1.5 Flash      │   │  │   Procurement Guidelines       │
│  │  → Format Response       │   │  │   Cold Chain Docs              │
│  └──────────────────────────┘   │  │   Quality Standards            │
│                                 │  │   Supplier Agreements          │
│  Memory │ Tools │ RAG Pipeline  │  └────────────────────────────────┘
└─────────────────────────────────┘
```

---

## 3. Request Flow

### 3.1 Inventory Data Query Flow
```
User: "How much fresh milk do we have in stock?"
  → React sends POST /api/chat
  → NestJS validates JWT, RBAC, input
  → NestJS forwards to Python AI Service
  → LangGraph: Input Node → Intent Detection (DB query)
  → Source Detection: STRUCTURED
  → Database Retrieval Node: SQL query to PostgreSQL
  → Context Builder: injects real stock rows into prompt
  → Gemini 1.5 Flash: generates answer ONLY from injected data
  → Response Formatter: structures JSON response
  → NestJS: returns to Frontend
  → React: renders in chat UI
```

### 3.2 Policy/Document Query Flow
```
User: "What is our cold chain handling procedure?"
  → LangGraph: Intent Detection (document query)
  → Source Detection: VECTOR
  → Vector Retrieval Node: ChromaDB semantic search
  → Retrieved chunks injected into Gemini prompt
  → Gemini answers ONLY from retrieved documents
```

### 3.3 Hybrid Query Flow
```
User: "Are our low-stock items covered by our restocking policy?"
  → LangGraph: Intent Detection (hybrid)
  → Parallel retrieval: DB (low stock data) + Vector (restock policy)
  → Both contexts merged and injected
  → Gemini synthesizes grounded answer
```

---

## 4. Component Descriptions

### 4.1 React Frontend
- **Chat Interface**: Streaming-capable conversational UI with message history
- **Inventory Dashboard**: Real-time stock levels, expiry alerts, warehouse heatmaps
- **Analytics Module**: Recharts visualizations of stock trends, consumption rates
- **Alert Center**: Low-stock, expiry, and anomaly notifications
- **Authentication**: JWT-based login with role-based UI rendering

### 4.2 NestJS API Gateway
- **Role**: Central request orchestration, validation, and auth enforcement
- **Auth Module**: JWT generation, refresh tokens, user management
- **RBAC Guards**: Admin, Manager, Analyst, Viewer roles
- **Inventory Module**: Exposes PostgreSQL inventory data via REST
- **Chat Module**: Proxies AI requests to Python service
- **Analytics Module**: Aggregated inventory analytics endpoints
- **Validation**: class-validator DTOs on all inputs

### 4.3 Python AI Service (FastAPI + LangGraph)
The core AI engine. All LLM interactions occur here.

**LangGraph Nodes:**
| Node | Responsibility |
|------|---------------|
| `input_node` | Sanitize and structure user input |
| `intent_detection_node` | Classify query intent using Gemini |
| `source_detection_node` | Decide DB / Vector / Hybrid routing |
| `db_retrieval_node` | Execute safe parameterized SQL |
| `vector_retrieval_node` | ChromaDB semantic search |
| `hybrid_retrieval_node` | Merge DB + Vector results |
| `context_builder_node` | Assemble retrieved context into prompt |
| `gemini_response_node` | Call Gemini 1.5 Flash with context |
| `response_formatter_node` | Format final structured response |
| `memory_node` | Persist conversation history |

### 4.4 PostgreSQL Database
- **Core Tables**: products, inventory, warehouses, suppliers, stock_movements, expiry_records,
  procurement_orders, shipment_tracking, warehouse_logs
- **Indexing**: Composite indexes on high-cardinality query patterns
- **Relationships**: Full foreign key constraints with cascade rules

### 4.5 ChromaDB Vector Database
- Stores embedded chunks of: SOPs, procurement policies, quality standards, cold chain docs
- Embedding model: Gemini `text-embedding-004`
- Collections: `inventory_policies`, `warehouse_sops`, `quality_standards`, `logistics_docs`

---

## 5. Security Architecture

```
┌─────────────────────────────────────────────────┐
│              SECURITY LAYERS                     │
│                                                  │
│  1. HTTPS (TLS 1.3) — Transit encryption        │
│  2. JWT (RS256) — Stateless authentication       │
│  3. RBAC — Role-based route guards               │
│  4. Input Validation — DTO validation layer      │
│  5. Parameterized SQL — SQLi prevention          │
│  6. Prompt Injection Guard — Input sanitization  │
│  7. Rate Limiting — Per-IP and per-user          │
│  8. Secrets Management — .env + Docker secrets   │
└─────────────────────────────────────────────────┘
```

---

## 6. Deployment Architecture

```
Docker Compose (Development)          Kubernetes (Production)
─────────────────────────────         ──────────────────────────
frontend:3000                         Ingress → frontend Service
backend:3001                          backend Deployment (2 replicas)
ai-service:8000                       ai-service Deployment (2 replicas)
postgres:5432                         postgres StatefulSet
chromadb:8001                         chromadb StatefulSet
nginx:80/443 (reverse proxy)          HPA on cpu/memory metrics
```

---

## 7. Data Flow & AI Safety

The LLM (Gemini) **never** directly accesses any database. All data retrieval is
performed by backend services that:
1. Execute safe, parameterized queries
2. Transform results into context strings
3. Inject context into prompts with explicit grounding instructions
4. Instruct the model to refuse answers outside retrieved context

This eliminates hallucination of inventory data — the model can only report
what the backend has explicitly retrieved and provided.

---

## 8. Folder Structure

```
chatbot/
├── docs/                          # Architecture and API documentation
├── database/                      # SQL schemas and seed data
├── ai-service/                    # Python FastAPI + LangGraph service
│   ├── app/
│   │   ├── graph/                 # LangGraph nodes and workflow
│   │   ├── services/              # DB service, vector service
│   │   ├── rag/                   # RAG pipeline and ingestion
│   │   ├── models/                # Pydantic schemas
│   │   ├── api/                   # FastAPI routers
│   │   └── tools/                 # LangChain tools
│   └── knowledge_base/            # Source documents for RAG
├── backend/                       # NestJS API Gateway
│   └── src/
│       ├── modules/               # Feature modules (auth, inventory, chat)
│       ├── middleware/            # Logging, request ID
│       ├── guards/                # JWT, RBAC guards
│       ├── common/                # Shared DTOs, filters, interceptors
│       └── database/              # TypeORM entities and migrations
├── frontend/                      # React + Tailwind application
│   └── src/
│       ├── components/            # Chat UI, Dashboard, common components
│       ├── pages/                 # Route-level page components
│       ├── hooks/                 # Custom React hooks
│       ├── services/              # Axios API clients
│       ├── store/                 # Zustand state management
│       └── types/                 # TypeScript type definitions
└── docker/                        # Docker and Nginx configuration
```
