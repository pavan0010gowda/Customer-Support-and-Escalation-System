"""Container entrypoint for a2a-specialist: auto-ingests ChromaDB if empty, then starts Uvicorn."""

import os
from pathlib import Path

import chromadb
import uvicorn

from scripts.ingest_docs import COLLECTION_NAME, ingest


def ensure_chroma_populated() -> None:
    """Run PDF ingestion automatically when chroma_db is missing or empty."""
    chroma_dir = Path(os.getenv("CHROMA_DIR", "/app/chroma_db"))
    chroma_dir.mkdir(parents=True, exist_ok=True)

    needs_ingest = not any(chroma_dir.iterdir())
    if not needs_ingest:
        try:
            client = chromadb.PersistentClient(path=str(chroma_dir))
            collection = client.get_collection(name=COLLECTION_NAME)
            if collection.count() == 0:
                needs_ingest = True
        except Exception:
            needs_ingest = True

    if needs_ingest:
        print(f"[A2A ENTRYPOINT] ChromaDB at {chroma_dir} is empty — running scripts/ingest_docs.py...")
        count = ingest(chroma_dir=chroma_dir)
        print(f"[A2A ENTRYPOINT] Auto-ingestion finished with {count} indexed sections.")
    else:
        print(f"[A2A ENTRYPOINT] Existing ChromaDB found at {chroma_dir} — skipping ingestion.")


def main() -> None:
    ensure_chroma_populated()
    host = os.getenv("A2A_HOST", "0.0.0.0")
    port = int(os.getenv("A2A_PORT", "8001"))
    print(f"[A2A ENTRYPOINT] Starting A2A Support Specialist on {host}:{port}")
    uvicorn.run("a2a_specialist.server:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
