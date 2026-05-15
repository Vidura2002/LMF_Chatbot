"""
Conversation Memory Service
---------------------------
Stores and retrieves per-session conversation history using an in-memory store
with optional persistence. In production, replace with Redis or PostgreSQL.
"""
from __future__ import annotations
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional
from app.models.schemas import ChatMessage
from app.config import settings

logger = logging.getLogger(__name__)

# In-memory session store: {session_id: {"messages": [...], "last_access": datetime}}
# Replace with Redis in production for horizontal scaling
_session_store: dict[str, dict] = defaultdict(lambda: {"messages": [], "last_access": datetime.utcnow()})

SESSION_TTL_HOURS = 24


def get_conversation_history(session_id: str) -> list[ChatMessage]:
    """Retrieve the last N turns of conversation for a session."""
    session = _session_store[session_id]
    session["last_access"] = datetime.utcnow()
    messages = session["messages"]
    # Return only the most recent turns to stay within context window
    max_turns = settings.MAX_CONVERSATION_TURNS
    return messages[-max_turns:] if len(messages) > max_turns else messages


def save_turn(session_id: str, user_message: str, assistant_response: str) -> None:
    """Persist a completed conversation turn."""
    session = _session_store[session_id]
    session["messages"].extend([
        ChatMessage(role="user", content=user_message),
        ChatMessage(role="assistant", content=assistant_response),
    ])
    session["last_access"] = datetime.utcnow()
    logger.debug(f"Saved turn for session {session_id} — total messages: {len(session['messages'])}")


def clear_session(session_id: str) -> None:
    """Clear conversation history for a session."""
    if session_id in _session_store:
        del _session_store[session_id]
        logger.info(f"Cleared session {session_id}")


def purge_expired_sessions() -> int:
    """Remove sessions older than SESSION_TTL_HOURS. Call periodically."""
    cutoff = datetime.utcnow() - timedelta(hours=SESSION_TTL_HOURS)
    expired = [
        sid for sid, data in _session_store.items()
        if data["last_access"] < cutoff
    ]
    for sid in expired:
        del _session_store[sid]
    if expired:
        logger.info(f"Purged {len(expired)} expired sessions")
    return len(expired)


def format_history_for_prompt(history: list[ChatMessage]) -> str:
    """Convert message history to a formatted string for prompt injection.
    Includes the last 6 turns (12 messages) with up to 300 chars per message
    to provide rich context for follow-up queries."""
    if not history:
        return ""
    # Use last 12 messages (6 turns) for richer conversational context
    recent = history[-12:] if len(history) > 12 else history
    lines = ["Previous conversation:"]
    for msg in recent:
        role_label = "User" if msg.role == "user" else "Assistant"
        content = msg.content[:300] + "..." if len(msg.content) > 300 else msg.content
        lines.append(f"{role_label}: {content}")
    return "\n".join(lines)
