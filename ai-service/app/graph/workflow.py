"""
LangGraph Workflow — Main Orchestration
----------------------------------------
Defines the complete directed graph of nodes that process every user query.
Routing logic is implemented as conditional edges based on GraphState.

Workflow:
  input → intent_detection → routing_decision
    ├─ database  → db_retrieval → context_builder → gemini_response → memory
    ├─ vector    → vector_retrieval → context_builder → gemini_response → memory
    ├─ hybrid    → hybrid_retrieval → context_builder → gemini_response → memory
    └─ none      → context_builder → gemini_response → memory
"""
from __future__ import annotations
import logging
import time
from langgraph.graph import StateGraph, END
from app.models.schemas import GraphState, RetrievalSource
from app.graph.nodes.intent_detection import intent_detection_node
from app.graph.nodes.retrieval_nodes import (
    db_retrieval_node,
    vector_retrieval_node,
    hybrid_retrieval_node,
)
from app.graph.nodes.context_builder import context_builder_node
from app.graph.nodes.gemini_response import gemini_response_node
from app.services import memory_service

logger = logging.getLogger(__name__)


# ============================================================
# INPUT AND MEMORY NODES (thin wrappers)
# ============================================================

def input_node(state: GraphState) -> GraphState:
    """Enrich state with conversation history from memory store."""
    history = memory_service.get_conversation_history(state.session_id)
    return GraphState(**{**state.model_dump(), "conversation_history": history})


def memory_node(state: GraphState) -> GraphState:
    """Persist completed turn to memory store."""
    memory_service.save_turn(
        session_id=state.session_id,
        user_message=state.user_message,
        assistant_response=state.final_response,
    )
    return state


# ============================================================
# ROUTING CONDITION
# ============================================================

def route_by_source(state: dict) -> str:
    """
    Conditional edge function — LangGraph passes raw dict state here.
    Determines which retrieval node to invoke based on retrieval_source.
    """
    source = state.get("retrieval_source", RetrievalSource.NONE)
    if isinstance(source, RetrievalSource):
        source = source.value

    if source == RetrievalSource.DATABASE or source == "database":
        return "db_retrieval"
    elif source == RetrievalSource.VECTOR or source == "vector":
        return "vector_retrieval"
    elif source == RetrievalSource.HYBRID or source == "hybrid":
        return "hybrid_retrieval"
    else:
        return "context_builder"


# ============================================================
# GRAPH CONSTRUCTION
# ============================================================

def build_workflow() -> StateGraph:
    """
    Construct and compile the LangGraph StateGraph.
    Returns a compiled graph ready to invoke.
    """
    # Use dict-based state for LangGraph compatibility
    graph = StateGraph(dict)

    # Register all nodes
    graph.add_node("input", lambda s: input_node(GraphState(**s)).model_dump())
    graph.add_node("intent_detection", lambda s: intent_detection_node(GraphState(**s)).model_dump())
    graph.add_node("db_retrieval", lambda s: db_retrieval_node(GraphState(**s)).model_dump())
    graph.add_node("vector_retrieval", lambda s: vector_retrieval_node(GraphState(**s)).model_dump())
    graph.add_node("hybrid_retrieval", lambda s: hybrid_retrieval_node(GraphState(**s)).model_dump())
    graph.add_node("context_builder", lambda s: context_builder_node(GraphState(**s)).model_dump())
    graph.add_node("gemini_response", lambda s: gemini_response_node(GraphState(**s)).model_dump())
    graph.add_node("memory", lambda s: memory_node(GraphState(**s)).model_dump())

    # Entry point
    graph.set_entry_point("input")

    # Linear edges
    graph.add_edge("input", "intent_detection")

    # Conditional routing after intent detection
    graph.add_conditional_edges(
        "intent_detection",
        route_by_source,
        {
            "db_retrieval": "db_retrieval",
            "vector_retrieval": "vector_retrieval",
            "hybrid_retrieval": "hybrid_retrieval",
            "context_builder": "context_builder",
        },
    )

    # All retrieval paths converge at context_builder
    graph.add_edge("db_retrieval", "context_builder")
    graph.add_edge("vector_retrieval", "context_builder")
    graph.add_edge("hybrid_retrieval", "context_builder")

    # Final generation and memory
    graph.add_edge("context_builder", "gemini_response")
    graph.add_edge("gemini_response", "memory")
    graph.add_edge("memory", END)

    return graph.compile()


# Singleton compiled workflow
_compiled_workflow = None


def get_workflow():
    global _compiled_workflow
    if _compiled_workflow is None:
        _compiled_workflow = build_workflow()
        logger.info("LangGraph workflow compiled successfully")
    return _compiled_workflow


async def process_query(
    session_id: str,
    user_message: str,
    user_id: str,
    user_role: str = "viewer",
    warehouse_context: str | None = None,
) -> dict:
    """
    Main entry point for processing a user query through the LangGraph workflow.
    Returns a dict compatible with ChatResponse schema.
    """
    start_time = time.monotonic()

    initial_state = GraphState(
        session_id=session_id,
        user_message=user_message,
        user_id=user_id,
        user_role=user_role,
        warehouse_context=warehouse_context,
    ).model_dump()

    try:
        workflow = get_workflow()
        final_state = await workflow.ainvoke(initial_state)
        final = GraphState(**final_state)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        logger.info(
            f"Query processed: session={session_id}, intent={final.detected_intent}, "
            f"source={final.retrieval_source}, time={elapsed_ms}ms"
        )

        return {
            "session_id": session_id,
            "message": final.final_response,
            "intent": str(final.detected_intent),
            "retrieval_source": str(final.retrieval_source),
            "sources": [s.model_dump() for s in final.source_documents],
            "confidence": final.response_confidence,
            "processing_time_ms": elapsed_ms,
        }

    except Exception as e:
        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        logger.error(f"Workflow failed: {e}", exc_info=True)
        return {
            "session_id": session_id,
            "message": "An internal error occurred. Please try again.",
            "intent": "unknown",
            "retrieval_source": "none",
            "sources": [],
            "confidence": 0.0,
            "processing_time_ms": elapsed_ms,
        }
