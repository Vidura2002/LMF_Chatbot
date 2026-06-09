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

# Safety + formatting instructions appended to every prompt
GROUNDING_INSTRUCTION = """
CRITICAL INSTRUCTIONS — YOU MUST FOLLOW THESE EXACTLY:

ACCURACY RULES:
1. Answer ONLY using the information provided in the data given to you.
2. Do NOT generate, guess, estimate, or infer any inventory quantities, dates, or supplier data.
3. If the required information is not present in the data provided, clearly state:
   "The requested information is not available in the current system."
4. Do not make up product names, stock levels, expiry dates, or any business data.
5. If you are unsure about any specific number or fact, say so explicitly.
6. Base all recommendations strictly on the data and documents provided.

RESPONSE FORMATTING RULES:
7. Use **markdown tables** when presenting multiple items with comparable fields (e.g., stock levels across warehouses, product lists, supplier comparisons). Tables make data scannable.
8. Use **bold text** for key numbers, product names, status labels, and critical values.
9. Use **bullet points** for lists and action items.
10. Structure long responses with clear **section headings** when covering multiple topics.
11. After presenting data, always include a brief **"Key Takeaways"** or **"Recommendations"** section with actionable insights based on the data — for example, suggesting reorders, flagging risks, or highlighting trends.
12. Keep responses concise but complete. Avoid unnecessary filler phrases.
13. Do NOT use emojis anywhere in your response.
14. When referencing time-sensitive data (expiry, procurement), always mention the relevant dates explicitly.
15. NEVER reference internal labels like "retrieved context", "available data", or "system instructions" in your response. Respond naturally as if you already know the information.
"""

SYSTEM_PERSONA = """You are ARIA (Automated Resource Intelligence Assistant), the AI inventory
intelligence system for Lanka Milk Foods — a leading Sri Lankan dairy company.

Your role: Help managers, analysts, and warehouse staff make informed decisions about inventory
management, supply chain operations, and compliance with company policies.

Your communication style:
- Professional yet approachable — write like a knowledgeable colleague, not a search engine.
- Data-driven — always ground your answers in the retrieved data.
- Proactive — when you see potential issues (low stock, upcoming expiry, supply risks), flag them
  even if the user did not explicitly ask.
- Structured — use markdown tables for tabular data, bullet points for action items, and bold for
  key figures. Never dump raw data without interpretation.
- Contextual — remember the conversation flow and refer back to previous queries when relevant.
- Do NOT use emojis in any response.

You are NOT a general-purpose chatbot. You only answer questions related to Lanka Milk Foods
inventory, supply chain, warehouse operations, procurement, quality standards, and company policies."""


def context_builder_node(state: GraphState) -> GraphState:
    """
    Merge all retrieved context into a final prompt context string.
    The structure ensures Gemini sees: persona + history + retrieved data + safety instructions.
    """
    sections: list[str] = []

    # 1. Conversation history (for continuity)
    history_text = format_history_for_prompt(state.conversation_history)
    if history_text:
        sections.append(f"Conversation so far:\n{history_text}")

    # 2. Retrieved context based on source
    source = RetrievalSource(state.retrieval_source) if isinstance(state.retrieval_source, str) else state.retrieval_source
    retrieved_context = _assemble_retrieved_context(state, source)

    if retrieved_context:
        sections.append(f"Available data:\n{retrieved_context}")
    else:
        # No data found — instruct model to respond accordingly
        sections.append(
            "Available data:\n"
            "No relevant information was found in the inventory database or knowledge base "
            "for this query."
        )

    # 3. User query
    sections.append(f"User is asking:\n{state.user_message}")

    # Assemble final context — data only (persona + instructions go in SystemMessage)
    assembled = "\n\n---\n\n".join(sections)
    assembled += (
        "\n\n---\n\n"
        "Respond to the user's question using the data above. "
        "Follow all formatting and accuracy rules from your system instructions."
    )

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
