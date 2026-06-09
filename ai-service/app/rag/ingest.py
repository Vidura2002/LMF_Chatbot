"""
RAG Document Ingestion Pipeline
---------------------------------
Reads documents from the knowledge_base/ directory, chunks them,
generates embeddings via Gemini, and stores them in ChromaDB.

Run once to initialize the vector store:
  python -m app.rag.ingest

Re-run whenever knowledge base documents are updated.
"""
from __future__ import annotations
import logging
import os
import json
from pathlib import Path
from typing import Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.config import settings

logger = logging.getLogger(__name__)

KNOWLEDGE_BASE_DIR = Path(__file__).parent.parent.parent / "knowledge_base"

# Document → collection mapping (subdir name → collection name)
COLLECTION_DIR_MAP = {
    "policies": settings.CHROMA_COLLECTION_POLICIES,
    "sops": settings.CHROMA_COLLECTION_SOPS,
    "quality": settings.CHROMA_COLLECTION_QUALITY,
    "logistics": settings.CHROMA_COLLECTION_LOGISTICS,
}

# Chunking strategy — optimized for policy/SOP documents
TEXT_SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def get_chroma_client() -> chromadb.HttpClient:
    return chromadb.HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_or_create_collection(client: chromadb.HttpClient, name: str):
    """Get existing collection or create new one with cosine distance."""
    try:
        return client.get_collection(name=name)
    except Exception:
        return client.create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )


def chunk_document(text: str, source: str, collection: str) -> list[dict]:
    """Split document into chunks with metadata."""
    chunks = TEXT_SPLITTER.split_text(text)
    return [
        {
            "id": f"{source}__chunk_{i}",
            "text": chunk,
            "metadata": {
                "source": source,
                "collection": collection,
                "chunk_index": i,
                "total_chunks": len(chunks),
            },
        }
        for i, chunk in enumerate(chunks)
        if chunk.strip()
    ]


def embed_and_upsert(
    collection,
    chunks: list[dict],
    embeddings_model: HuggingFaceEmbeddings,
    batch_size: int = 50,
) -> int:
    """Generate embeddings and upsert to ChromaDB in batches."""
    total = 0
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        ids = [c["id"] for c in batch]
        metadatas = [c["metadata"] for c in batch]

        vectors = embeddings_model.embed_documents(texts)

        collection.upsert(
            ids=ids,
            embeddings=vectors,
            documents=texts,
            metadatas=metadatas,
        )
        total += len(batch)
        logger.info(f"  Upserted batch {i // batch_size + 1}: {len(batch)} chunks")

    return total


def ingest_directory(
    subdir: str,
    collection_name: str,
    client: chromadb.HttpClient,
    embeddings: GoogleGenerativeAIEmbeddings,
    force_reingest: bool = False,
) -> int:
    """Ingest all .txt and .json documents from a knowledge base subdirectory."""
    doc_dir = KNOWLEDGE_BASE_DIR / subdir
    if not doc_dir.exists():
        logger.warning(f"Knowledge base directory not found: {doc_dir}")
        return 0

    collection = get_or_create_collection(client, collection_name)
    total_chunks = 0

    for file_path in sorted(doc_dir.iterdir()):
        if file_path.suffix not in (".txt", ".json", ".md", ".pdf"):
            continue

        logger.info(f"Processing: {file_path.name}")
        text = _read_document(file_path)
        if not text:
            continue

        chunks = chunk_document(text, source=file_path.name, collection=collection_name)

        # Skip if already ingested (unless forced)
        if not force_reingest:
            existing_ids = {c["id"] for c in chunks}
            try:
                existing = collection.get(ids=list(existing_ids))
                if len(existing["ids"]) == len(chunks):
                    logger.info(f"  Skipping {file_path.name} — already ingested")
                    continue
            except Exception:
                pass

        count = embed_and_upsert(collection, chunks, embeddings)
        total_chunks += count
        logger.info(f"  Ingested {file_path.name}: {count} chunks")

    return total_chunks


def _read_document(path: Path) -> str:
    """Read document content, supporting txt/md, json, and pdf formats."""
    try:
        if path.suffix == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError:
                logger.error("pypdf not installed — cannot read PDF files. pip install pypdf")
                return ""
            reader = PdfReader(str(path))
            pages = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    pages.append(f"--- Page {i + 1} ---\n{text.strip()}")
            return "\n\n".join(pages)
        elif path.suffix == ".json":
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            # Support {"title": ..., "content": ...} or flat string
            if isinstance(data, dict):
                return f"{data.get('title', '')}\n\n{data.get('content', '')}"
            return str(data)
        else:
            return path.read_text(encoding="utf-8")
    except Exception as e:
        logger.error(f"Failed to read {path}: {e}")
        return ""


def run_ingestion(force_reingest: bool = False) -> None:
    """Main ingestion entry point — processes all knowledge base directories."""
    logger.info("Starting RAG document ingestion pipeline...")

    client = get_chroma_client()
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
    )

    total = 0
    for subdir, collection_name in COLLECTION_DIR_MAP.items():
        logger.info(f"\nIngesting [{subdir}] → collection '{collection_name}'")
        count = ingest_directory(subdir, collection_name, client, embeddings, force_reingest)
        total += count
        logger.info(f"  [{subdir}] done: {count} chunks")

    logger.info(f"\nIngestion complete. Total chunks stored: {total}")


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    force = "--force" in sys.argv
    run_ingestion(force_reingest=force)
