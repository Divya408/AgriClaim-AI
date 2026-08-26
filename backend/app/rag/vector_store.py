"""
Vector store for semantic retrieval.

EMBEDDING MODEL NOTE
---------------------
This project's runtime network is restricted to package registries
(pypi/npm) and does not have access to model hubs (e.g. huggingface.co),
so downloading a pretrained sentence-transformer at setup time is not
reliable in this sandboxed environment. As the project brief explicitly
allows ("if a sophisticated feature cannot realistically be implemented
locally, create a functional fallback ... and clearly document it"), this
module uses a **TF-IDF vector embedding** (scikit-learn) as the semantic
representation. This is a legitimate, well-understood embedding technique
and produces real (non-fake) similarity rankings — it is just simpler than
a deep neural sentence embedding.

TO UPGRADE TO A NEURAL EMBEDDING MODEL LATER:
  pip install sentence-transformers
  Replace `TfidfVectorStore` internals with:
      from sentence_transformers import SentenceTransformer
      model = SentenceTransformer("all-MiniLM-L6-v2")
      vectors = model.encode(texts)
  The rest of the RAG pipeline (BM25, hybrid fusion, reranking, citations)
  is fully independent of the embedding technique and needs no changes,
  since this module exposes the same `add()` / `search()` interface either way.

If ChromaDB is installed in your environment (`pip install chromadb`) you
may swap the in-memory numpy store below for a persistent Chroma collection
without changing any other module — this class is intentionally isolated
behind a small interface.
"""
from __future__ import annotations

import os
import pickle
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.rag.chunker import Chunk


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float


class TfidfVectorStore:
    def __init__(self, persist_path: str):
        self.persist_path = persist_path
        self.chunks: List[Chunk] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None
        self._load_if_exists()

    def _load_if_exists(self):
        if os.path.exists(self.persist_path):
            try:
                with open(self.persist_path, "rb") as f:
                    data = pickle.load(f)
                self.chunks = data["chunks"]
                self.vectorizer = data["vectorizer"]
                self.matrix = data["matrix"]
            except Exception:
                self.chunks, self.vectorizer, self.matrix = [], None, None

    def persist(self):
        os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
        with open(self.persist_path, "wb") as f:
            pickle.dump({"chunks": self.chunks, "vectorizer": self.vectorizer, "matrix": self.matrix}, f)

    def rebuild(self, chunks: List[Chunk]):
        """Full rebuild of the index from a list of chunks (simple, robust for a demo-scale KB)."""
        self.chunks = chunks
        texts = [c.text for c in chunks] or [""]
        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=20000, ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(texts)
        self.persist()

    def add(self, chunks: List[Chunk]):
        """Append new chunks and rebuild (fine for demo/document-scale knowledge bases)."""
        self.rebuild(self.chunks + chunks)

    def is_empty(self) -> bool:
        return len(self.chunks) == 0

    def search(self, query: str, top_k: int = 10) -> List[ScoredChunk]:
        if self.is_empty() or self.vectorizer is None:
            return []
        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.matrix)[0]
        top_idx = np.argsort(sims)[::-1][:top_k]
        return [ScoredChunk(self.chunks[i], float(sims[i])) for i in top_idx if sims[i] > 0]
