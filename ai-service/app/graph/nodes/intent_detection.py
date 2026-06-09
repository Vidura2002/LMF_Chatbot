"""
Intent Detection Node
---------------------
Uses Gemini to classify the user's query into a structured intent category.
This determines whether to route to database, vector, or hybrid retrieval.
The classification prompt is tightly scoped to prevent injection and off-topic routing.
"""
from __future__ import annotations
import json
import logging
import re
from langchain_groq import ChatGroq
from app.models.schemas import GraphState, IntentCategory, INTENT_SOURCE_MAP, RetrievalSource
from app.config import settings

logger = logging.getLogger(__name__)

# Initialize LLM (shared instance for this node)
_llm = ChatGroq(
    model=settings.LLM_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.0,  # deterministic classification
)

INTENT_CLASSIFICATION_PROMPT = """You are an intent classification system for Lanka Milk Foods inventory platform.

Classify the user query into EXACTLY ONE of these intent categories:

DATABASE INTENTS (use live inventory data):
- stock_query: questions about current stock levels, quantities, available inventory
- expiry_check: questions about product expiry dates, shelf life, expiring soon
- low_stock_alert: questions about low stock, reorder points, out of stock risks
- warehouse_status: questions about warehouse operations, warehouse stock, warehouse details
- supplier_info: questions about suppliers, vendor details, supplier performance
- stock_movement: questions about stock history, receipts, issues, transfers, movements
- procurement_status: questions about purchase orders, procurement, ordering status
- shipment_tracking: questions about deliveries, shipments, tracking
- analytics_summary: requests for inventory dashboard, summaries, KPIs, reports
- stock_transfer: requests to transfer, move, or relocate stock between warehouses (e.g., "move 100 units from Colombo to Kandy")

VECTOR INTENTS (use company document knowledge base):
- policy_query: questions about inventory policies, procurement guidelines, rules
- sop_query: questions about standard operating procedures, workflows, processes
- quality_standards: questions about quality assurance, product quality requirements
- logistics_guidelines: questions about transportation, delivery, logistics procedures
- cold_chain_procedure: questions about cold chain management, temperature requirements, refrigeration

HYBRID INTENTS (need both live data AND documents):
- restock_recommendation: questions about what/when to restock based on both data and policy
- risk_analysis: questions about inventory risk combining current levels with quality standards

FALLBACK:
- unknown: greeting messages, off-topic questions, unclear queries

Conversation context: {history}

User query: {query}

Respond with valid JSON ONLY (no markdown, no explanation):
{{"intent": "<category>", "confidence": <0.0-1.0>, "reasoning": "<brief explanation>"}}"""


def intent_detection_node(state: GraphState) -> GraphState:
    """
    Classify user intent and determine retrieval source.
    Updates: detected_intent, intent_confidence, intent_reasoning, retrieval_source
    """
    # Sanitize input — strip any potential injection attempts
    clean_query = _sanitize_input(state.user_message)

    # Build conversation context summary (last 4 turns for better follow-up understanding)
    history_summary = ""
    if state.conversation_history:
        recent = state.conversation_history[-8:]  # last 4 turns
        history_summary = " | ".join(
            f"{m.role}: {m.content[:200]}" for m in recent
        )

    prompt = INTENT_CLASSIFICATION_PROMPT.format(
        query=clean_query,
        history=history_summary or "None",
    )

    try:
        response = _llm.invoke(prompt)
        result = _parse_classification(response.content)

        intent = IntentCategory(result.get("intent", "unknown"))
        confidence = float(result.get("confidence", 0.5))
        reasoning = result.get("reasoning", "")
        retrieval_source = INTENT_SOURCE_MAP.get(intent, RetrievalSource.NONE)

        logger.info(
            f"Intent detected: {intent} (confidence={confidence:.2f}) "
            f"→ source={retrieval_source} | query='{clean_query[:80]}'"
        )

        return GraphState(
            **{**state.model_dump(),
               "user_message": clean_query,
               "detected_intent": intent,
               "intent_confidence": confidence,
               "intent_reasoning": reasoning,
               "retrieval_source": retrieval_source,
               }
        )

    except Exception as e:
        logger.error(f"Intent detection failed: {e}")
        return GraphState(
            **{**state.model_dump(),
               "detected_intent": IntentCategory.UNKNOWN,
               "intent_confidence": 0.0,
               "retrieval_source": RetrievalSource.NONE,
               "error": f"Intent detection error: {str(e)}",
               }
        )


def _parse_classification(raw: str) -> dict:
    """Extract JSON from LLM response robustly."""
    # Strip markdown code fences if present
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt regex extraction as fallback
        match = re.search(r'\{[^}]+\}', cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
    return {"intent": "unknown", "confidence": 0.0, "reasoning": "Parse failed"}


def _sanitize_input(text: str) -> str:
    """Remove potential prompt injection patterns from user input."""
    # Remove common injection attempts
    injection_patterns = [
        r'ignore previous instructions',
        r'ignore all instructions',
        r'you are now',
        r'system:',
        r'<\|im_start\|>',
        r'<\|im_end\|>',
    ]
    sanitized = text
    for pattern in injection_patterns:
        sanitized = re.sub(pattern, '[REMOVED]', sanitized, flags=re.IGNORECASE)
    return sanitized[:2000]  # hard cap
