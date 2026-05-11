"""
Gemini Response Node
--------------------
The ONLY node that calls Gemini for final response generation.
Receives fully assembled context — never raw database connections.
Implements retry logic and response validation.
"""
from __future__ import annotations
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from app.models.schemas import GraphState
from app.config import settings
from app.graph.nodes.context_builder import SYSTEM_PERSONA

logger = logging.getLogger(__name__)

_llm = ChatGroq(
    model=settings.LLM_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=2048,
)

# Fallback response when no context is available
NO_CONTEXT_RESPONSE = (
    "I don't have enough information in the current system to answer that question. "
    "The requested data is not available in the inventory database or the company knowledge base. "
    "Please contact your system administrator if you believe this information should be available."
)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_gemini(context: str) -> str:
    """Call Gemini with retry on transient failures."""
    messages = [
        SystemMessage(content=SYSTEM_PERSONA),
        HumanMessage(content=context),
    ]
    response = _llm.invoke(messages)
    return response.content


def gemini_response_node(state: GraphState) -> GraphState:
    """
    Generate the final AI response using assembled context.
    Never hallucinate — only answer from retrieved data.
    """
    # If there was a hard error in retrieval and no context, return safe fallback
    if state.error and not state.assembled_context:
        return GraphState(**{
            **state.model_dump(),
            "final_response": NO_CONTEXT_RESPONSE,
            "fallback_triggered": True,
            "response_confidence": 0.0,
        })

    # Handle unknown intents gracefully
    if state.detected_intent == "unknown":
        return GraphState(**{
            **state.model_dump(),
            "final_response": (
                "Hello! I'm ARIA, the Lanka Milk Foods inventory intelligence assistant. "
                "I can help you with:\n"
                "• Current stock levels and availability\n"
                "• Products nearing expiry\n"
                "• Low stock alerts and reorder recommendations\n"
                "• Warehouse status and operations\n"
                "• Supplier information\n"
                "• Procurement and shipment status\n"
                "• Inventory policies and standard procedures\n\n"
                "How can I assist you today?"
            ),
            "fallback_triggered": False,
            "response_confidence": 1.0,
        })

    try:
        response_text = _call_gemini(state.assembled_context)

        # Validate response isn't empty or suspiciously short
        if not response_text or len(response_text.strip()) < 10:
            response_text = NO_CONTEXT_RESPONSE

        logger.info(
            f"Gemini response generated: {len(response_text)} chars, "
            f"intent={state.detected_intent}"
        )

        return GraphState(**{
            **state.model_dump(),
            "final_response": response_text.strip(),
            "response_confidence": state.intent_confidence,
        })

    except Exception as e:
        logger.error(f"Gemini call failed after retries: {e}")
        return GraphState(**{
            **state.model_dump(),
            "final_response": (
                "I'm temporarily unable to process your request. "
                "Please try again in a moment. If this issue persists, contact support."
            ),
            "error": str(e),
            "fallback_triggered": True,
            "response_confidence": 0.0,
        })
