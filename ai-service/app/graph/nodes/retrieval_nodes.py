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
    Passes conversation history for follow-up context preservation.
    """
    intent = state.detected_intent
    query = state.user_message
    wh = state.warehouse_context  # may restrict results to one warehouse
    history = state.conversation_history  # for follow-up context

    try:
        context = _route_db_query(intent, query, wh, history)
        logger.info(f"DB retrieval complete for intent={intent}, chars={len(context)}")
        return GraphState(**{**state.model_dump(), "db_context": context})

    except Exception as e:
        logger.error(f"DB retrieval error: {e}")
        return GraphState(**{
            **state.model_dump(),
            "db_context": "Database retrieval encountered an error.",
            "error": str(e),
        })


def _route_db_query(
    intent: str,
    query: str,
    warehouse_id: str | None,
    history: list | None = None,
) -> str:
    """Map intent category to the appropriate database service function.
    Uses conversation history to preserve context from prior turns."""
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
        # Try extracting days from current query first
        days = _extract_days_hint(query, default=None)
        if days is None:
            # Fall back to conversation history for follow-up queries
            days = _extract_days_from_history(history) or 30
        # Also check for product-specific expiry queries
        product_hint = _extract_product_hint(query)
        specific = _extract_quoted_or_named_product(query)
        product_search = specific or product_hint
        if product_search:
            # Get expiry for specific product with the right time window
            result = db.get_expiry_alerts(days, warehouse_id)
            product_stock = db.get_stock_for_product(product_search)
            return f"{result}\n\n{product_stock}"
        return db.get_expiry_alerts(days, warehouse_id)
    elif intent_enum == IntentCategory.WAREHOUSE_STATUS:
        return db.get_warehouse_summary()

    elif intent_enum == IntentCategory.SUPPLIER_INFO:
        supplier_hint = _extract_supplier_hint(query)
        return db.get_supplier_info(supplier_hint)

    elif intent_enum == IntentCategory.STOCK_MOVEMENT:
        product_hint = _extract_product_hint(query)
        return db.get_stock_movements(product_hint)

    elif intent_enum == IntentCategory.SHIPMENT_TRACKING:
        tracking_hint = _extract_tracking_hint(query)
        return db.get_shipment_status(tracking_hint)

    elif intent_enum == IntentCategory.PROCUREMENT_STATUS:
        return db.get_procurement_status()

    elif intent_enum == IntentCategory.ANALYTICS_SUMMARY:
        return db.get_analytics_dashboard()

    elif intent_enum == IntentCategory.STOCK_TRANSFER:
        # Extract transfer parameters from natural language
        product, source, dest, qty = _extract_transfer_params(query)
        if product and source and dest and qty:
            return db.simulate_stock_transfer(product, source, dest, qty)
        # Fallback: if we can't parse all params, provide helpful context
        return (
            "To simulate a stock transfer, I need:\n"
            "  - Product name (e.g., Fresh Milk 1L)\n"
            "  - Source warehouse (e.g., Colombo)\n"
            "  - Destination warehouse (e.g., Kandy)\n"
            "  - Quantity to transfer\n\n"
            "Example: 'Move 100 units of Fresh Milk from Colombo to Kandy'\n\n"
            + db.get_inventory_summary(warehouse_id)
        )

    elif intent_enum == IntentCategory.RESTOCK_RECOMMENDATION:
        # Combine low stock + expiry + demand forecast
        low_stock = db.get_low_stock_products(warehouse_id)
        forecast = db.get_reorder_forecast(warehouse_id)
        return f"{low_stock}\n\n{forecast}"

    elif intent_enum == IntentCategory.RISK_ANALYSIS:
        # Combine expiry + waste + low stock for full risk picture
        low_stock = db.get_low_stock_products(warehouse_id)
        expiry = db.get_expiry_alerts(30, warehouse_id)
        waste = db.get_waste_report()
        return f"{low_stock}\n\n{expiry}\n\n{waste}"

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


def _extract_days_hint(query: str, default: int | None = 30) -> int | None:
    """Extract day count from natural language: 'next 7 days', 'within a week', etc.
    Returns None if no time hint found and default is None."""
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


def _extract_days_from_history(history: list | None) -> int | None:
    """Scan recent conversation history for a time constraint (e.g., '7 days').
    Used to preserve context in follow-up queries like 'how about toned milk'
    when the user previously asked about '7 days'."""
    if not history:
        return None
    # Check the last 6 messages (3 turns) for time hints
    recent = history[-6:] if len(history) > 6 else history
    for msg in reversed(recent):
        content = msg.content if hasattr(msg, 'content') else str(msg)
        result = _extract_days_hint(content, default=None)
        if result is not None:
            return result
    return None


def _extract_tracking_hint(query: str) -> str | None:
    """Extract a tracking number from the query, if present."""
    import re
    # Match patterns like TRK-xxx, SHIP-xxx, or alphanumeric tracking IDs
    m = re.search(r'\b(TRK[-\w]+|SHIP[-\w]+|[A-Z]{2,4}-\d{4,}[-\w]*)\b', query, re.IGNORECASE)
    return m.group(1) if m else None


# Well-known LMF warehouse name patterns for extraction
_WAREHOUSE_TERMS = [
    "colombo central", "colombo port", "galle", "kandy", "jaffna",
    "colombo", "southern", "northern", "regional",
]


def _extract_transfer_params(query: str) -> tuple[str | None, str | None, str | None, int | None]:
    """Extract (product, source_warehouse, dest_warehouse, quantity) from natural language.
    Handles patterns like:
      - 'move 100 units of Fresh Milk from Colombo to Kandy'
      - 'transfer 50 yogurt from Galle warehouse to Colombo'
    """
    import re
    q = query.lower()

    # Extract quantity
    qty = None
    qty_match = re.search(r'(\d+)\s*(?:units?|packs?|cases?|litres?|kg)?', q)
    if qty_match:
        qty = int(qty_match.group(1))

    # Extract source and destination using "from X to Y" pattern
    source = None
    dest = None
    from_to = re.search(r'from\s+(.+?)\s+to\s+(.+?)(?:\s*$|\s*\?|\s*\.)', q)
    if from_to:
        source_text = from_to.group(1).strip()
        dest_text = from_to.group(2).strip()
        # Match against known warehouse names
        for wh in _WAREHOUSE_TERMS:
            if wh in source_text and not source:
                source = wh
            if wh in dest_text and not dest:
                dest = wh

    # Extract product — try named product first, then product terms
    product = None
    # Remove the "from...to..." part to isolate product
    clean_q = re.sub(r'from\s+.+?to\s+.+', '', q)
    clean_q = re.sub(r'\d+\s*(?:units?|packs?|cases?|litres?|kg)?', '', clean_q)
    clean_q = re.sub(r'(?:move|transfer|relocate|send|ship)\s*', '', clean_q).strip()
    # Check against known product terms
    for term in _PRODUCT_TERMS:
        if term in clean_q:
            product = term
            break
    # If no known term, try to extract remaining text as product name
    if not product:
        remaining = re.sub(r'\b(?:of|the|some|a|an)\b', '', clean_q).strip()
        if remaining and len(remaining) > 2:
            product = remaining

    return product, source, dest, qty
