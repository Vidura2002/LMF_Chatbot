"""
Pydantic schemas — shared data models for the AI service.
These define the contract between the API layer and the LangGraph workflow.
"""
from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class RetrievalSource(str, Enum):
    DATABASE = "database"
    VECTOR = "vector"
    HYBRID = "hybrid"
    NONE = "none"


class IntentCategory(str, Enum):
    # Database-backed intents
    STOCK_QUERY = "stock_query"
    EXPIRY_CHECK = "expiry_check"
    LOW_STOCK_ALERT = "low_stock_alert"
    WAREHOUSE_STATUS = "warehouse_status"
    SUPPLIER_INFO = "supplier_info"
    STOCK_MOVEMENT = "stock_movement"
    PROCUREMENT_STATUS = "procurement_status"
    SHIPMENT_TRACKING = "shipment_tracking"
    ANALYTICS_SUMMARY = "analytics_summary"
    STOCK_TRANSFER = "stock_transfer"
    # Vector-backed intents
    POLICY_QUERY = "policy_query"
    SOP_QUERY = "sop_query"
    QUALITY_STANDARDS = "quality_standards"
    LOGISTICS_GUIDELINES = "logistics_guidelines"
    COLD_CHAIN_PROCEDURE = "cold_chain_procedure"
    # Hybrid intents
    RESTOCK_RECOMMENDATION = "restock_recommendation"
    RISK_ANALYSIS = "risk_analysis"
    # Out-of-scope
    UNKNOWN = "unknown"


# Map intent → default retrieval source
INTENT_SOURCE_MAP: dict[IntentCategory, RetrievalSource] = {
    IntentCategory.STOCK_QUERY: RetrievalSource.DATABASE,
    IntentCategory.EXPIRY_CHECK: RetrievalSource.DATABASE,
    IntentCategory.LOW_STOCK_ALERT: RetrievalSource.DATABASE,
    IntentCategory.WAREHOUSE_STATUS: RetrievalSource.DATABASE,
    IntentCategory.SUPPLIER_INFO: RetrievalSource.DATABASE,
    IntentCategory.STOCK_MOVEMENT: RetrievalSource.DATABASE,
    IntentCategory.PROCUREMENT_STATUS: RetrievalSource.DATABASE,
    IntentCategory.SHIPMENT_TRACKING: RetrievalSource.DATABASE,
    IntentCategory.ANALYTICS_SUMMARY: RetrievalSource.DATABASE,
    IntentCategory.STOCK_TRANSFER: RetrievalSource.DATABASE,
    IntentCategory.POLICY_QUERY: RetrievalSource.VECTOR,
    IntentCategory.SOP_QUERY: RetrievalSource.VECTOR,
    IntentCategory.QUALITY_STANDARDS: RetrievalSource.VECTOR,
    IntentCategory.LOGISTICS_GUIDELINES: RetrievalSource.VECTOR,
    IntentCategory.COLD_CHAIN_PROCEDURE: RetrievalSource.VECTOR,
    IntentCategory.RESTOCK_RECOMMENDATION: RetrievalSource.HYBRID,
    IntentCategory.RISK_ANALYSIS: RetrievalSource.HYBRID,
    IntentCategory.UNKNOWN: RetrievalSource.NONE,
}


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Unique conversation session identifier")
    message: str = Field(..., min_length=1, max_length=2000)
    user_id: str
    user_role: str = Field(default="viewer")
    warehouse_context: Optional[str] = None   # restrict to specific warehouse


class SourceDocument(BaseModel):
    content: str
    source: str
    metadata: dict[str, Any] = {}


class ChatResponse(BaseModel):
    session_id: str
    message: str
    intent: str
    retrieval_source: str
    sources: list[SourceDocument] = []
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    processing_time_ms: int = 0


class GraphState(BaseModel):
    """
    The complete state object that flows through the LangGraph workflow.
    Each node reads from and writes to this state.
    """
    # Input
    session_id: str = ""
    user_message: str = ""
    user_id: str = ""
    user_role: str = "viewer"
    warehouse_context: Optional[str] = None

    # Conversation history (injected from memory store)
    conversation_history: list[ChatMessage] = []

    # Intent detection results
    detected_intent: IntentCategory = IntentCategory.UNKNOWN
    intent_confidence: float = 0.0
    intent_reasoning: str = ""

    # Routing decision
    retrieval_source: RetrievalSource = RetrievalSource.NONE

    # Retrieved contexts
    db_context: str = ""
    vector_context: str = ""
    source_documents: list[SourceDocument] = []

    # Built prompt context
    assembled_context: str = ""

    # Final response
    final_response: str = ""
    response_confidence: float = 1.0

    # Error tracking
    error: Optional[str] = None
    fallback_triggered: bool = False

    class Config:
        use_enum_values = True
