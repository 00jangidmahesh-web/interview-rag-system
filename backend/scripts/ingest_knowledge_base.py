"""
Builds/refreshes the Chroma vector index from data/knowledge_base/.

Expected layout -- either flat files named after the role, or a subfolder per role:

    data/knowledge_base/ai_ml_engineer.txt
    data/knowledge_base/backend_engineer.txt
    data/knowledge_base/data_analyst.txt

    -- or, once you drop in the real assigned textbook PDFs --

    data/knowledge_base/AI-ML Engineer/mitchell_machine_learning.pdf
    data/knowledge_base/AI-ML Engineer/hundred_page_ml_book.pdf
    data/knowledge_base/Backend Engineer/...

Run from the backend/ directory:
    python scripts/ingest_knowledge_base.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config import settings, SUPPORTED_ROLES  # noqa: E402
from app.services import rag  # noqa: E402
from app.services.resume_parser import extract_text_from_pdf  # noqa: E402

# Maps a plain-filename slug back to the canonical role name used everywhere else
# in the app (must match app.config.SUPPORTED_ROLES exactly).
FILENAME_TO_ROLE = {
    "ai_ml_engineer": "AI/ML Engineer",
    "backend_engineer": "Backend Engineer",
    "data_analyst": "Data Analyst",
}


def _read_file_text(path: str) -> str:
    if path.lower().endswith(".pdf"):
        with open(path, "rb") as f:
            return extract_text_from_pdf(f.read())
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def main():
    kb_dir = settings.knowledge_base_dir
    if not os.path.isdir(kb_dir):
        print(f"Knowledge base directory not found: {kb_dir}")
        return

    total_chunks = 0
    for entry in sorted(os.listdir(kb_dir)):
        full_path = os.path.join(kb_dir, entry)

        if os.path.isdir(full_path):
            # subfolder-per-role layout
            role = entry if entry in SUPPORTED_ROLES else entry.replace("_", " ").replace("-", "/")
            for fname in sorted(os.listdir(full_path)):
                fpath = os.path.join(full_path, fname)
                if not fname.lower().endswith((".pdf", ".txt")):
                    continue
                text = _read_file_text(fpath)
                n = rag.ingest_role_document(role, fname, text)
                total_chunks += n
                print(f"  [{role}] {fname}: {n} chunks")
        elif entry.lower().endswith((".pdf", ".txt")):
            # flat-file-named-after-role layout
            slug = os.path.splitext(entry)[0].lower()
            role = FILENAME_TO_ROLE.get(slug)
            if not role:
                print(f"  skipping {entry}: no role mapping (add one to FILENAME_TO_ROLE)")
                continue
            text = _read_file_text(full_path)
            n = rag.ingest_role_document(role, entry, text)
            total_chunks += n
            print(f"  [{role}] {entry}: {n} chunks")

    print(f"\nDone. Total chunks indexed: {total_chunks}")
    print(f"Collection now has {rag.collection_count()} chunks total.")


if __name__ == "__main__":
    main()
