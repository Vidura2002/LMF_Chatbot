"""
Vector Retrieval Service (ChromaDB + Gemini Embeddings)
--------------------------------------------------------
Handles semantic search against the knowledge base of company documents.
Used for policies, SOPs, quality standards, and logistics guidelines.
The LLM never queries this directly — the LangGraph workflow does.
"""
from __future__ import annotations
import logging
from typing import Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.embeddings import HuggingFaceEmbeddings
from app.config import settings
from app.models.schemas import SourceDocument

logger = logging.getLogger(__name__)

# Singleton clients
_chroma_client: Optional[chromadb.HttpClient] = None
_embeddings: Optional[HuggingFaceEmbeddings] = None

# Collection names — map logical category to ChromaDB collection
COLLECTION_MAP = {
    "policies": settings.CHROMA_COLLECTION_POLICIES,
    "sops": settings.CHROMA_COLLECTION_SOPS,
    "quality": settings.CHROMA_COLLECTION_QUALITY,
    "logistics": settings.CHROMA_COLLECTION_LOGISTICS,
}


def get_chroma_client() -> chromadb.HttpClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.HttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


def get_embeddings() -> HuggingFaceEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
        )
    return _embeddings


def _get_query_embedding(query: str) -> list[float]:
    return get_embeddings().embed_query(query)


def retrieve_relevant_documents(
    query: str,
    collections: Optional[list[str]] = None,
    n_results: int = 5,
) -> tuple[str, list[SourceDocument]]:
    """
    Perform semantic search across one or more ChromaDB collections.
    Returns (formatted_context_string, list_of_source_documents).
    """
    client = get_chroma_client()
    query_embedding = _get_query_embedding(query)

    # Default: search all collections
    target_collections = collections or list(COLLECTION_MAP.values())
    all_results: list[dict] = []

    for collection_name in target_collections:
        try:
            collection = client.get_collection(name=collection_name)
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(n_results, collection.count()),
                include=["documents", "metadatas", "distances"],
            )
            if results["documents"] and results["documents"][0]:
                for doc, meta, dist in zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0],
                ):
                    all_results.append({
                        "content": doc,
                        "metadata": meta or {},
                        "distance": dist,
                        "collection": collection_name,
                    })
        except Exception as e:
            logger.warning(f"Collection {collection_name} retrieval failed: {e}")
            continue

    if not all_results:
        return "No relevant documents found in the knowledge base.", []

    # Sort by semantic similarity (lower distance = more relevant)
    all_results.sort(key=lambda x: x["distance"])
    top_results = all_results[:n_results]

    # Build source documents
    source_docs = [
        SourceDocument(
            content=r["content"],
            source=r["metadata"].get("source", r["collection"]),
            metadata=r["metadata"],
        )
        for r in top_results
    ]

    # Build context string for prompt injection
    context_parts = ["Relevant Knowledge Base Documents:"]
    for i, r in enumerate(top_results, 1):
        source_label = r["metadata"].get("source", r["collection"])
        context_parts.append(
            f"\n[Document {i}] Source: {source_label}\n"
            f"{r['content']}\n"
            f"{'─' * 60}"
        )

    return "\n".join(context_parts), source_docs


def get_policy_context(query: str) -> tuple[str, list[SourceDocument]]:
    """Search inventory policy and procurement guideline documents."""
    return retrieve_relevant_documents(
        query,
        collections=[
            COLLECTION_MAP["policies"],
            COLLECTION_MAP["sops"],
        ],
    )


def get_sop_context(query: str) -> tuple[str, list[SourceDocument]]:
    """Search standard operating procedure documents."""
    return retrieve_relevant_documents(
        query,
        collections=[COLLECTION_MAP["sops"]],
    )


def get_quality_context(query: str) -> tuple[str, list[SourceDocument]]:
    """Search quality assurance and dairy handling documents."""
    return retrieve_relevant_documents(
        query,
        collections=[COLLECTION_MAP["quality"]],
    )


def get_logistics_context(query: str) -> tuple[str, list[SourceDocument]]:
    """Search logistics, cold chain, and shipping guidelines."""
    return retrieve_relevant_documents(
        query,
        collections=[
            COLLECTION_MAP["logistics"],
            COLLECTION_MAP["quality"],
        ],
    )
