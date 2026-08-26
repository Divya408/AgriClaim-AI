# RAG Pipeline

## Full Pipeline

```
Documents (PDF/DOCX/TXT/MD in backend/data/documents/)
        │
        ▼
Document Loader (app/rag/loader.py)
  - PDF: pypdf text extraction per page
  - DOCX: python-docx paragraph extraction
  - TXT/MD: direct read
  - Scanned PDF page (no extractable text) → OCR hook (app/ocr/ocr_service.py)
        │
        ▼
Cleaning (clean_text): strip blank lines/whitespace noise
        │
        ▼
Chunking (app/rag/chunker.py)
  - ~180 words per chunk, 30-word overlap
  - Attaches metadata: document_id, document_name, document_type,
    source, page_number, section, crop, topic, created_at
        │
        ▼
Embedding (app/rag/vector_store.py)
  - TF-IDF vectorization (scikit-learn), 1-2 grams, English stopwords removed
  - Persisted to backend/data/vector_store.pkl
        │
        ▼
Keyword Index (app/rag/bm25_store.py)
  - BM25Okapi over tokenized chunk text
        │
        ▼
Hybrid Retrieval (app/rag/retriever.py)
  - fused_score = 0.55 * semantic_cosine + 0.45 * bm25_normalized
  - top `candidate_k` (default 15) candidates kept
        │
        ▼
Reranking (app/rag/retriever.py: Reranker)
  - rerank_score = 0.7 * fused_score + 0.25 * query-term overlap + phrase bonus
  - top_k (default 5) evidence chunks returned
        │
        ▼
LLM (app/llm/llm_service.py)
  - System prompt enforces: evidence-only, no invented clauses, explicit
    "insufficient evidence" statements, no approval/rejection language
  - Live mode: OpenAI-compatible chat completion
  - Demo mode: deterministic template built directly from evidence
        │
        ▼
Grounded response + citations (document, page, section, scores)
        │
        ▼
Claim Assistance Engine → PDF report
```

## Why Hybrid Instead of Vector-Only?

Insurance/agricultural text often contains exact terms that matter a great deal (e.g. "72 hours",
"notification period", a specific crop name). Pure semantic search can miss exact-term matches
that BM25 catches, while BM25 alone misses paraphrases. Fusing both, then reranking on lexical
overlap with the query, gives more robust top-k results for this domain — see `evaluate_rag.py`
for a small quantitative comparison harness (Precision@K / Recall@K / Hit Rate).

## Citations

Every retrieved chunk carries its `document_name`, `page_number`, and `section` in `metadata`.
These are surfaced in:
- The API response (`EvidenceSchema`)
- The UI evidence panel (New Assessment and Sources tabs)
- The generated PDF report ("Retrieved Evidence & Citations" section)

No citation is ever fabricated — if evidence is empty, the LLM service and claim engine say so
explicitly rather than inventing a source.

## Metadata Fields per Chunk

```
document_id, document_name, document_type, source,
page_number, section, crop, topic, created_at
```

`crop` and `topic` are populated by a small keyword heuristic (`infer_topic_and_crop`) purely to
demonstrate metadata-aware retrieval quality in the demo knowledge base — for a production
deployment, this would be replaced by structured metadata supplied at ingestion time.
