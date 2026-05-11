"""
Context Builder Node
--------------------
Assembles all retrieved context (DB + Vector) into a structured prompt
that Gemini will receive. This is the ONLY point where data is assembled
for the LLM — ensuring grounded, non-hallucinated responses.
"""
from __future__ import annotations
import logging
from app.models.schemas import GraphState, RetrievalSource
from app.services.memory_service import format_history_for_prompt

logger = logging.getLogger(__name__)

# Safety instruction appended to every prompt — instructs model never to hallucinate
GROUNDING_INSTRUCTION = """
CRITICAL INSTRUCTIONS — YOU MUST FOLLOW THESE EXACTLY:
1. Answer ONLY using the information provided in the [RETRIEVED CONTEXT] section below.
2. Do NOT generate, guess, estimate, or infer any inventory quantities, dates, or supplier data.
3. If the required information is not present in the retrieved context, respond with:
   "The requested information is not available in the current system."
4. Do not make up product names, stock levels, expiry dates, or any business data.
5. If you are unsure about any specific number or fact, say so explicitly.
6. Base all recommendations strictly on the data and documents provided.
"""

SYSTEM_PERSONA = """You are ARIA (Automated Resource Intelligence Assistant), the AI inventory
intelligence system for Lanka Milk Foods — a leading Sri Lankan dairy company. You help managers,
analysts, and warehouse staff with inventory insights, supply chain decisions, and operational
guidance. You are professional, precise, and data-driven."""


def context_builder_node(state: GraphState) -> GraphState:
    """
    Merge all retrieved context into a final prompt context string.
    The structure ensures Gemini sees: persona + history + retrieved data + safety instructions.
    """
    sections: list[str] = []

    # 1. Conversation history (for continuity)
    history_text = format_history_for_prompt(state.conversation_history)
    if history_text:
        sections.append(f"[CONVERSATION HISTORY]\n{history_text}")

    # 2. Retrieved context based on source
    source = RetrievalSource(state.retrieval_source) if isinstance(state.retrieval_source, str) else state.retrieval_source
    retrieved_context = _assemble_retrieved_context(state, source)

    if retrieved_context:
        sections.append(f"[RETRIEVED CONTEXT]\n{retrieved_context}")
    else:
        # No data found — instruct model to respond accordingly
        sections.append(
            "[RETRIEVED CONTEXT]\n"
            "No relevant information was found in the inventory database or knowledge base "
            "for this query."
        )

    # 3. User query
    sections.append(f"[USER QUERY]\n{state.user_message}")

    # Assemble final context
    assembled = f"{SYSTEM_PERSONA}\n\n{'=' * 60}\n\n"
    assembled += "\n\n".join(sections)
    assembled += f"\n\n{'=' * 60}\n{GROUNDING_INSTRUCTION}"

    logger.debug(f"Context assembled: {len(assembled)} chars, source={source}")

    return GraphState(**{**state.model_dump(), "assembled_context": assembled})


def _assemble_retrieved_context(state: GraphState, source: RetrievalSource) -> str:
    """Combine DB and/or vector context depending on routing decision."""
    parts: list[str] = []

    if source in (RetrievalSource.DATABASE, RetrievalSource.HYBRID):
        if state.db_context and state.db_context.strip():
            parts.append(f"[Live Inventory Database]\n{state.db_context}")

    if source in (RetrievalSource.VECTOR, RetrievalSource.HYBRID):
        if state.vector_context and state.vector_context.strip():
            parts.append(f"[Company Knowledge Base]\n{state.vector_context}")

    return "\n\n".join(parts)
