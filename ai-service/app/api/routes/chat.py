"""
Chat API Routes — FastAPI endpoints for the AI service.
The NestJS gateway calls these endpoints; they are NOT exposed directly to the frontend.
"""
from __future__ import annotations
import logging
from fastapi import APIRouter, HTTPException, Header, status
from app.models.schemas import ChatRequest, ChatResponse
from app.graph.workflow import process_query
from app.config import settings

router = APIRouter(prefix="/api/v1", tags=["chat"])
logger = logging.getLogger(__name__)


def _verify_internal_key(x_api_key: str | None) -> None:
    """Validate that requests come from the trusted NestJS gateway."""
    if x_api_key != settings.API_SECRET_KEY:
        logger.warning("Unauthorized internal API call — invalid API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key",
        )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """
    Process a user chat message through the LangGraph workflow.
    Called exclusively by the NestJS API gateway.
    """
    _verify_internal_key(x_api_key)

    result = await process_query(
        session_id=request.session_id,
        user_message=request.message,
        user_id=request.user_id,
        user_role=request.user_role,
        warehouse_context=request.warehouse_context,
    )

    return ChatResponse(**result)


@router.get("/health")
async def health():
    """Health check endpoint for Docker/k8s liveness probes."""
    return {"status": "healthy", "service": "lmf-ai-service"}


@router.post("/sessions/{session_id}/clear")
async def clear_session(
    session_id: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    """Clear conversation memory for a session."""
    _verify_internal_key(x_api_key)
    from app.services.memory_service import clear_session as _clear
    _clear(session_id)
    return {"cleared": True, "session_id": session_id}
