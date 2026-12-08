"""Ingest NovaTech Gadgets PDF documents into ChromaDB with Page & Section metadata.

Reads company_policy.pdf, product_manual.pdf, and customer_faq.pdf from DOCS_DIR,
splits each page into Section-level chunks, embeds with all-MiniLM-L6-v2, and
persists vectors and metadata into ChromaDB under CHROMA_DIR.
"""

import os
import re
from pathlib import Path

import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

DEFAULT_DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "docs"
DEFAULT_CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"
COLLECTION_NAME = "novatech_support_docs"

AUTHORITY_MAP = {
    "company_policy.pdf": ("policy", 1),
    "product_manual.pdf": ("manual", 2),
    "customer_faq.pdf": ("faq", 3),
}

SECTION_PATTERN = re.compile(r"(?=^Section\s+\d+(?:\.\d+)?\s*:)", re.MULTILINE)


def extract_section_chunks(pdf_path: Path) -> list[dict]:
    """Parse a PDF page-by-page and extract section-level chunks with metadata."""
    reader = PdfReader(str(pdf_path))
    filename = pdf_path.name
    authority, authority_rank = AUTHORITY_MAP.get(filename, ("faq", 3))
    chunks: list[dict] = []

    for page_idx, page in enumerate(reader.pages, start=1):
        raw_text = (page.extract_text() or "").strip()
        if not raw_text:
            continue

        # Normalize wrapped lines while keeping Section boundaries intact
        normalized = re.sub(r"\r\n?", "\n", raw_text)
        parts = [p.strip() for p in SECTION_PATTERN.split(normalized) if p.strip()]

        for sec_idx, part in enumerate(parts):
            if not part.startswith("Section "):
                continue
            lines = [ln.strip() for ln in part.splitlines() if ln.strip()]
            section_header = lines[0]
            body = " ".join(lines[1:]).strip() if len(lines) > 1 else ""
            if not body:
                continue

            citation = f"[{filename}, Page {page_idx} / {section_header}]"
            chunk_id = f"{pdf_path.stem}_p{page_idx}_s{sec_idx}"
            chunks.append(
                {
                    "id": chunk_id,
                    "text": f"{section_header}\n{body}",
                    "metadata": {
                        "source": filename,
                        "page": page_idx,
                        "section": section_header,
                        "authority": authority,
                        "authority_rank": authority_rank,
                        "citation": citation,
                    },
                }
            )
    return chunks


def ingest(docs_dir: Path | None = None, chroma_dir: Path | None = None) -> int:
    """Ingest all PDFs in docs_dir into ChromaDB and return total chunk count."""
    docs_path = Path(docs_dir or os.getenv("DOCS_DIR", str(DEFAULT_DOCS_DIR)))
    db_path = Path(chroma_dir or os.getenv("CHROMA_DIR", str(DEFAULT_CHROMA_DIR)))
    model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    pdf_files = sorted(docs_path.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF documents found in {docs_path}")

    all_chunks: list[dict] = []
    for pdf_file in pdf_files:
        file_chunks = extract_section_chunks(pdf_file)
        print(f"[INGEST] Parsed {pdf_file.name}: {len(file_chunks)} section chunks")
        all_chunks.extend(file_chunks)

    if not all_chunks:
        raise RuntimeError(f"No section chunks extracted from PDFs in {docs_path}")

    print(f"[INGEST] Loading embedding model: {model_name}")
    embedder = SentenceTransformer(model_name)
    embeddings = embedder.encode(
        [c["text"] for c in all_chunks],
        normalize_embeddings=True,
    ).tolist()

    db_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(db_path))

    # Recreate collection cleanly so repeated runs remain idempotent
    existing = [c.name for c in client.list_collections()]
    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    collection.add(
        ids=[c["id"] for c in all_chunks],
        documents=[c["text"] for c in all_chunks],
        metadatas=[c["metadata"] for c in all_chunks],
        embeddings=embeddings,
    )
    print(f"[INGEST] Stored {len(all_chunks)} chunks in ChromaDB at {db_path}")
    return len(all_chunks)


if __name__ == "__main__":
    ingest()
