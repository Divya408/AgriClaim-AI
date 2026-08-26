"""
Hybrid retrieval: fuses semantic (TF-IDF cosine) and keyword (BM25) scores,
then applies a reranking stage.

RERANKER NOTE: A cross-encoder reranker (e.g. ms-marco-MiniLM) would need a
model download unavailable in this sandboxed network. The reranker below
implements a legitimate, deterministic lexical-overlap + phrase-match boost
on the fused candidate set — a common lightweight reranking strategy. It is
isolated behind `Reranker.rerank()` so a real cross-encoder can be dropped
in later with no changes to the rest of the pipeline.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Dict

from app.rag.chunker import Chunk
from app.rag.vector_store import TfidfVectorStore, ScoredChunk
from app.rag.bm25_store import BM25Store

SEMANTIC_WEIGHT = 0.55
KEYWORD_WEIGHT = 0.45


@dataclass
class RetrievedEvidence:
    chunk: Chunk
    semantic_score: float
    keyword_score: float
    fused_score: float
    rerank_score: float


class Reranker:
    """Lightweight, deterministic reranker (see module docstring)."""

    def rerank(self, query: str, candidates: List[RetrievedEvidence]) -> List[RetrievedEvidence]:
        query_terms = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        reranked = []
        for cand in candidates:
            text_terms = re.findall(r"[a-zA-Z0-9]+", cand.chunk.text.lower())
            text_term_set = set(text_terms)
            overlap = len(query_terms & text_term_set) / max(len(query_terms), 1)
            # small boost if a multi-word query phrase appears verbatim
            phrase_bonus = 0.1 if query.lower().strip() and query.lower().strip() in cand.chunk.text.lower() else 0.0
            rerank_score = 0.7 * cand.fused_score + 0.25 * overlap + phrase_bonus
            cand.rerank_score = round(rerank_score, 4)
            reranked.append(cand)
        reranked.sort(key=lambda c: c.rerank_score, reverse=True)
        return reranked


class HybridRetriever:
    def __init__(self, vector_store: TfidfVectorStore, bm25_store: BM25Store):
        self.vector_store = vector_store
        self.bm25_store = bm25_store
        self.reranker = Reranker()

    def retrieve(self, query: str, top_k: int = 5, candidate_k: int = 15) -> List[RetrievedEvidence]:
        semantic_hits: List[ScoredChunk] = self.vector_store.search(query, top_k=candidate_k)
        keyword_hits: List[ScoredChunk] = self.bm25_store.search(query, top_k=candidate_k)

        by_id: Dict[str, RetrievedEvidence] = {}
        for hit in semantic_hits:
            by_id[hit.chunk.chunk_id] = RetrievedEvidence(
                chunk=hit.chunk, semantic_score=hit.score, keyword_score=0.0,
                fused_score=0.0, rerank_score=0.0,
            )
        for hit in keyword_hits:
            if hit.chunk.chunk_id in by_id:
                by_id[hit.chunk.chunk_id].keyword_score = hit.score
            else:
                by_id[hit.chunk.chunk_id] = RetrievedEvidence(
                    chunk=hit.chunk, semantic_score=0.0, keyword_score=hit.score,
                    fused_score=0.0, rerank_score=0.0,
                )

        candidates = list(by_id.values())
        for c in candidates:
            c.fused_score = round(SEMANTIC_WEIGHT * c.semantic_score + KEYWORD_WEIGHT * c.keyword_score, 4)

        candidates.sort(key=lambda c: c.fused_score, reverse=True)
        candidates = candidates[:candidate_k]

        reranked = self.reranker.rerank(query, candidates)
        return reranked[:top_k]
