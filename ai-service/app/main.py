"""
FastAPI Application Entry Point — Lanka Milk Foods AI Service
"""
import logging
import logging.config
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.routes.chat import router as chat_router

# Structured logging config
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: warm up DB connection pool and vector client."""
    logger.info("LMF AI Service starting up...")
    # Pre-initialize DB engine to validate connection
    try:
        from app.services.database_service import get_engine
        engine = get_engine()
        with engine.connect():
            logger.info("PostgreSQL connection pool initialized")
    except Exception as e:
        logger.error(f"Database connection failed at startup: {e}")

    # Pre-initialize vector client and run ingestion if collections are empty
    try:
        from app.services.vector_service import get_chroma_client
        from app.rag.ingest import run_ingestion, COLLECTION_DIR_MAP
        client = get_chroma_client()
        client.heartbeat()
        logger.info("ChromaDB connection verified")

        # Check if any collection is empty — if so run ingestion
        needs_ingest = False
        for collection_name in COLLECTION_DIR_MAP.values():
            try:
                col = client.get_collection(name=collection_name)
                if col.count() == 0:
                    needs_ingest = True
                    break
            except Exception:
                needs_ingest = True
                break

        if needs_ingest:
            logger.info("ChromaDB collections empty — running document ingestion...")
            import asyncio
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, run_ingestion)
            logger.info("Document ingestion complete")
        else:
            logger.info("ChromaDB collections already populated — skipping ingestion")

    except Exception as e:
        logger.warning(f"ChromaDB not available at startup (will retry on request): {e}")

    # Pre-compile LangGraph workflow
    from app.graph.workflow import get_workflow
    get_workflow()
    logger.info("LangGraph workflow compiled and ready")

    yield

    logger.info("LMF AI Service shutting down...")


app = FastAPI(
    title="Lanka Milk Foods — AI Inventory Intelligence Service",
    description="LangGraph-powered inventory AI backend with hybrid RAG retrieval",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — only allow NestJS gateway origin in production
allowed_origins = settings.ALLOWED_ORIGINS.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

app.include_router(chat_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.AI_SERVICE_PORT,
        reload=False,
        workers=2,
    )
