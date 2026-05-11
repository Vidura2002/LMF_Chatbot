"""
Retrieval Nodes — DB, Vector, and Hybrid
-----------------------------------------
These nodes fetch data from their respective sources and populate
GraphState with retrieved context. The LLM is NOT called here.
"""
from __future__ import annotations
import logging
from app.models.schemas import GraphState, IntentCategory, RetrievalSource, SourceDocument
from app.services import database_service as db
from app.services import vector_service as vs

logger = logging.getLogger(__name__)


# ============================================================
# DATABASE RETRIEVAL NODE
# ============================================================

def db_retrieval_node(state: GraphState) -> GraphState:
    """
    Route to the appropriate database query based on detected intent.
    All queries are parameterized — no raw SQL from user input.
    """
    intent = state.detected_intent
    query = state.user_message
    wh = state.warehouse_context  # may restrict results to one warehouse

    try:
        context = _route_db_query(intent, query, wh)
        logger.info(f"DB retrieval complete for intent={intent}, chars={len(context)}")
        return GraphState(**{**state.model_dump(), "db_context": context})

    except Exception as e:
        logger.error(f"DB retrieval error: {e}")
        return GraphState(**{
            **state.model_dump(),
            "db_context": "Database retrieval encountered an error.",
            "error": str(e),
        })


def _route_db_query(intent: str, query: str, warehouse_id: str | None) -> str:
    """Map intent category to the appropriate database service function."""
    intent_enum = IntentCategory(intent) if isinstance(intent, str) else intent

    if intent_enum == IntentCategory.STOCK_QUERY:
        # Try specific product name first, fall back to broad hint, then full summary
        specific = _extract_quoted_or_named_product(query)
        if specific:
            return db.get_stock_for_product(specific)
        product_hint = _extract_product_hint(query)
        if product_hint:
            return db.get_stock_for_product(product_hint)
        return db.get_inventory_summary(warehouse_id)

    elif intent_enum == IntentCategory.LOW_STOCK_ALERT:
        return db.get_low_stock_products(warehouse_id)

    elif intent_enum == IntentCategory.EXPIRY_CHECK:
        days = _extract_days_hint(query, default=30)
        return db.get_expiry_alerts(days, warehouse_id)

    elif intent_enum == IntentCategory.WAREHOUSE_STATUS:
        return db.get_warehouse_summary()

    elif intent_enum == IntentCategory.SUPPLIER_INFO:
        supplier_hint = _extract_supplier_hint(query)
        return db.get_supplier_info(supplier_hint)

    elif intent_enum == IntentCategory.STOCK_MOVEMENT:
        product_hint = _extract_product_hint(query)
        return db.get_stock_movements(product_hint)

    elif intent_enum == IntentCategory.PROCUREMENT_STATUS:
        return db.get_procurement_status()

    elif intent_enum == IntentCategory.ANALYTICS_SUMMARY:
        return db.get_analytics_dashboard()

    elif intent_enum in (IntentCategory.RESTOCK_RECOMMENDATION, IntentCategory.RISK_ANALYSIS):
        # Hybrid — retrieve both low-stock and expiry data
        low_stock = db.get_low_stock_products(warehouse_id)
        expiry = db.get_expiry_alerts(30, warehouse_id)
        return f"{low_stock}\n\n{expiry}"

    else:
        return db.get_inventory_summary(warehouse_id)


# ============================================================
# VECTOR RETRIEVAL NODE
# ============================================================

def vector_retrieval_node(state: GraphState) -> GraphState:
    """Retrieve semantically relevant documents from ChromaDB."""
    intent = state.detected_intent
    query = state.user_message
    intent_enum = IntentCategory(intent) if isinstance(intent, str) else intent

    try:
        context, source_docs = _route_vector_query(intent_enum, query)
        logger.info(
            f"Vector retrieval complete: {len(source_docs)} docs, intent={intent}"
        )
        return GraphState(**{
            **state.model_dump(),
            "vector_context": context,
            "source_documents": source_docs,
        })

    except Exception as e:
        logger.error(f"Vector retrieval error: {e}")
        return GraphState(**{
            **state.model_dump(),
            "vector_context": "Knowledge base retrieval encountered an error.",
            "error": str(e),
        })


def _route_vector_query(
    intent: IntentCategory,
    query: str,
) -> tuple[str, list[SourceDocument]]:
    """Map intent to the appropriate vector search."""
    if intent == IntentCategory.POLICY_QUERY:
        return vs.get_policy_context(query)
    elif intent == IntentCategory.SOP_QUERY:
        return vs.get_sop_context(query)
    elif intent == IntentCategory.QUALITY_STANDARDS:
        return vs.get_quality_context(query)
    elif intent in (IntentCategory.LOGISTICS_GUIDELINES, IntentCategory.COLD_CHAIN_PROCEDURE):
        return vs.get_logistics_context(query)
    elif intent in (IntentCategory.RESTOCK_RECOMMENDATION, IntentCategory.RISK_ANALYSIS):
        # Hybrid: pull from all collections
        return vs.retrieve_relevant_documents(query)
    else:
        return vs.retrieve_relevant_documents(query)


# ============================================================
# HYBRID RETRIEVAL NODE
# ============================================================

def hybrid_retrieval_node(state: GraphState) -> GraphState:
    """
    Execute BOTH database and vector retrieval in parallel context.
    Used for intents that need live data + policy knowledge simultaneously.
    """
    # Run both retrievals
    db_state = db_retrieval_node(state)
    vector_state = vector_retrieval_node(state)

    logger.info("Hybrid retrieval complete — merged DB + Vector contexts")

    return GraphState(**{
        **state.model_dump(),
        "db_context": db_state.db_context,
        "vector_context": vector_state.vector_context,
        "source_documents": vector_state.source_documents,
        "error": db_state.error or vector_state.error,
    })


# ============================================================
# HELPERS — Extract hints from natural language queries
# ============================================================

# Well-known Lanka Milk Foods product terms
_PRODUCT_TERMS = [
    "fresh milk", "toned milk", "uht", "yogurt", "yoghurt", "cheddar",
    "cheese", "butter", "cream", "ice cream", "milk powder", "skim milk",
    "full cream", "tetra pak", "packaging", "probiotic",
]

_SUPPLIER_TERMS = [
    "ambewela", "highland", "tetra pak", "ceylon sugar", "kelani", "lanka refrigerated",
]


def _extract_quoted_or_named_product(query: str) -> str | None:
    """Extract product name from quoted text or 'cost/price of X' patterns."""
    import re
    # Quoted: "Lanka Fresh Milk 1L" or 'something'
    m = re.search(r'["\']([^"\']+)["\']', query)
    if m:
        return m.group(1)
    # "cost of X", "price of X", "stock of X", "level of X"
    m = re.search(
        r'(?:cost|price|stock|level|details?|info)\s+(?:of|for)\s+(.+?)(?:\?|$)',
        query, re.IGNORECASE
    )
    if m:
        return m.group(1).strip()
    return None


def _extract_product_hint(query: str) -> str | None:
    q = query.lower()
    for term in _PRODUCT_TERMS:
        if term in q:
            return term
    return None


def _extract_supplier_hint(query: str) -> str | None:
    q = query.lower()
    for term in _SUPPLIER_TERMS:
        if term in q:
            return term
    return None


def _extract_days_hint(query: str, default: int = 30) -> int:
    """Extract day count from natural language: 'next 7 days', 'within a week', etc."""
    import re
    patterns = [
        (r'\b(\d+)\s*days?\b', lambda m: int(m.group(1))),
        (r'\bweek\b', lambda m: 7),
        (r'\bmonth\b', lambda m: 30),
        (r'\btomorrow\b', lambda m: 1),
        (r'\btoday\b', lambda m: 0),
    ]
    q = query.lower()
    for pattern, extractor in patterns:
        match = re.search(pattern, q)
        if match:
            return extractor(match)
    return default
