"""ChromaDB + sentence-transformers RAG retriever for NovaTech Gadgets documents."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

from scripts.ingest_docs import COLLECTION_NAME

DEFAULT_CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"
DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embedder() -> SentenceTransformer:
    """Load and cache the local sentence-transformers embedding model."""
    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
    print(f"[RAG] Loading embedding model: {model_name}")
    return SentenceTransformer(model_name)


def get_collection() -> chromadb.Collection:
    """Return the persisted ChromaDB collection for NovaTech documents."""
    chroma_dir = os.getenv("CHROMA_DIR", str(DEFAULT_CHROMA_DIR))
    client = chromadb.PersistentClient(path=chroma_dir)
    return client.get_collection(name=COLLECTION_NAME)


def retrieve_evidence(query: str, top_k: int = 6) -> dict[str, Any]:
    """Retrieve top-k chunks with metadata and compute similarity & authority signals."""
    collection = get_collection()
    total_docs = collection.count()
    if total_docs == 0:
        return {
            "passages": [],
            "citations": [],
            "max_similarity": 0.0,
            "authorities_found": [],
        }

    embedder = get_embedder()
    query_vec = embedder.encode([query], normalize_embeddings=True).tolist()
    n_results = min(top_k, total_docs)

    results = collection.query(
        query_embeddings=query_vec,
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    passages: list[dict[str, Any]] = []
    citations: list[str] = []
    authorities_found: set[str] = set()
    max_similarity = 0.0

    for doc_text, meta, dist in zip(docs, metas, distances):
        similarity = round(1.0 - float(dist), 4)
        max_similarity = max(max_similarity, similarity)
        citation = meta.get(
            "citation",
            f"[{meta.get('source', 'unknown')}, Page {meta.get('page', '?')} / {meta.get('section', '?')}]",
        )
        authority = str(meta.get("authority", "faq")).lower()
        authorities_found.add(authority)

        passages.append(
            {
                "source": meta.get("source", "unknown"),
                "page": meta.get("page", 1),
                "section": meta.get("section", "General"),
                "authority": authority,
                "authority_rank": int(meta.get("authority_rank", 3)),
                "citation": citation,
                "similarity": similarity,
                "content": doc_text,
            }
        )
        if citation not in citations:
            citations.append(citation)

    # Sort retrieved passages by semantic similarity descending (keep top-k readable)
    passages.sort(key=lambda item: item["similarity"], reverse=True)
    print(f"[RAG CITATIONS] Retrieved {len(passages)} chunks (max_sim={max_similarity:.4f}): {citations}")

    return {
        "passages": passages,
        "citations": citations,
        "max_similarity": max_similarity,
        "authorities_found": sorted(authorities_found),
    }
