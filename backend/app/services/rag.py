"""
RAG core: chunking + embedding + persistent vector store + retrieval.

Ingestion (offline, via scripts/ingest_knowledge_base.py):
    data/knowledge_base/<role folder or file>  -->  chunks  -->  embeddings  -->  Chroma

Retrieval (online, called per interview session):
    query text  -->  embedding  -->  Chroma similarity search filtered by role
"""
import os
import re
from typing import List, Dict

import chromadb
from chromadb.utils import embedding_functions

from app.config import settings

_client = None
_collection = None
_embedding_fn = None


def _get_client():
    global _client
    if _client is None:
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        _client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    return _client


def _get_embedding_fn():
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
    return _embedding_fn


def get_collection():
    global _collection
    if _collection is None:
        _collection = _get_client().get_or_create_collection(
            name="knowledge_base",
            embedding_function=_get_embedding_fn(),
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """
    Recursive-ish character chunking: split on paragraph boundaries first, then pack
    paragraphs into ~chunk_size windows with `overlap` characters carried into the
    next chunk, so a concept explained across a paragraph break isn't lost.
    """
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, current = [], ""

    for para in paragraphs:
        if len(current) + len(para) + 1 <= chunk_size:
            current = f"{current}\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            # start new chunk, carrying overlap tail from previous chunk
            tail = current[-overlap:] if current else ""
            current = f"{tail}\n{para}".strip()
            # if a single paragraph is itself bigger than chunk_size, hard-split it
            while len(current) > chunk_size:
                chunks.append(current[:chunk_size])
                current = current[chunk_size - overlap:]
    if current:
        chunks.append(current)
    return chunks


def ingest_role_document(role: str, source_name: str, text: str) -> int:
    """Chunk + embed + upsert one document's text into the collection under `role`."""
    collection = get_collection()
    chunks = chunk_text(text)
    if not chunks:
        return 0

    ids = [f"{role}::{source_name}::{i}" for i in range(len(chunks))]
    metadatas = [{"role": role, "source": source_name, "chunk_index": i} for i in range(len(chunks))]
    collection.upsert(ids=ids, documents=chunks, metadatas=metadatas)
    return len(chunks)


def retrieve(role: str, query: str, top_k: int = None) -> List[Dict]:
    """Return top-k chunks for a role, each as {"id", "text", "metadata"}."""
    top_k = top_k or settings.retrieval_top_k
    collection = get_collection()
    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"role": role},
    )
    out = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    for _id, doc, meta in zip(ids, docs, metas):
        out.append({"id": _id, "text": doc, "metadata": meta})
    return out


def collection_count() -> int:
    try:
        return get_collection().count()
    except Exception:
        return 0
