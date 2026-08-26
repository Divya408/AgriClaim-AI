"""
BM25 keyword retrieval — the exact-match / lexical half of the hybrid search.
"""
from __future__ import annotations

import re
from typing import List

import numpy as np
from rank_bm25 import BM25Okapi

from app.rag.chunker import Chunk
from app.rag.vector_store import ScoredChunk

_TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


class BM25Store:
    def __init__(self):
        self.chunks: List[Chunk] = []
        self.bm25: BM25Okapi | None = None

    def rebuild(self, chunks: List[Chunk]):
        self.chunks = chunks
        tokenized = [_tokenize(c.text) for c in chunks] or [[]]
        self.bm25 = BM25Okapi(tokenized)

    def is_empty(self) -> bool:
        return len(self.chunks) == 0

    def search(self, query: str, top_k: int = 10) -> List[ScoredChunk]:
        if self.is_empty() or self.bm25 is None:
            return []
        scores = self.bm25.get_scores(_tokenize(query))
        if scores.max() > 0:
            scores = scores / scores.max()  # normalize to 0..1 for fair fusion with cosine sim
        top_idx = np.argsort(scores)[::-1][:top_k]
        return [ScoredChunk(self.chunks[i], float(scores[i])) for i in top_idx if scores[i] > 0]
