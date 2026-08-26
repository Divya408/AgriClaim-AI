"""
Orchestrates: documents -> loader -> cleaning -> chunking -> metadata ->
embedding (vector store) + BM25 index build.
"""
from __future__ import annotations

import os
import uuid
from typing import List

from app.config import settings
from app.rag.loader import load_document, clean_text
from app.rag.chunker import chunk_page_text, infer_topic_and_crop, Chunk
from app.rag.vector_store import TfidfVectorStore
from app.rag.bm25_store import BM25Store
from app.rag.retriever import HybridRetriever


class RagIndex:
    def __init__(self):
        self.vector_store = TfidfVectorStore(settings.VECTOR_DB_PATH)
        self.bm25_store = BM25Store()
        self.retriever = HybridRetriever(self.vector_store, self.bm25_store)
        if not self.vector_store.is_empty():
            self.bm25_store.rebuild(self.vector_store.chunks)

    def index_directory(self, directory: str) -> int:
        """Index every supported file in a directory. Returns number of chunks indexed."""
        all_chunks: List[Chunk] = []
        for fname in sorted(os.listdir(directory)):
            path = os.path.join(directory, fname)
            if not os.path.isfile(path):
                continue
            ext = os.path.splitext(fname.lower())[1]
            if ext not in settings.ALLOWED_DOC_EXT:
                continue
            try:
                all_chunks.extend(self._chunk_file(path))
            except Exception as e:
                print(f"[indexer] Skipping {fname}: {e}")
        if all_chunks:
            self.vector_store.rebuild(all_chunks)
            self.bm25_store.rebuild(all_chunks)
        return len(all_chunks)

    def index_uploaded_file(self, path: str) -> int:
        new_chunks = self._chunk_file(path)
        if new_chunks:
            self.vector_store.add(new_chunks)
            self.bm25_store.rebuild(self.vector_store.chunks)
        return len(new_chunks)

    def _chunk_file(self, path: str) -> List[Chunk]:
        doc = load_document(path)
        document_id = str(uuid.uuid4())
        chunks: List[Chunk] = []
        for page in doc.pages:
            text = clean_text(page.text)
            if not text:
                continue
            topic, crop = infer_topic_and_crop(text)
            chunks.extend(
                chunk_page_text(
                    text=text,
                    document_id=document_id,
                    document_name=doc.document_name,
                    document_type=doc.document_type,
                    page_number=page.page_number,
                    source=doc.document_name,
                    crop=crop,
                    topic=topic,
                )
            )
        return chunks

    def stats(self):
        return {
            "total_chunks": len(self.vector_store.chunks),
            "documents": sorted({c.metadata["document_name"] for c in self.vector_store.chunks}),
        }


_rag_index_instance: RagIndex | None = None


def get_rag_index() -> RagIndex:
    global _rag_index_instance
    if _rag_index_instance is None:
        _rag_index_instance = RagIndex()
    return _rag_index_instance
