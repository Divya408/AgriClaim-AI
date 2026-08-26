# Architecture

## High-Level Data Flow

```
                       ┌───────────────────────┐
                       │      Farmer (UI)      │
                       │ image / text / voice  │
                       └───────────┬───────────┘
                                   │  POST /api/analyze
                                   ▼
                       ┌───────────────────────┐
                       │      FastAPI app      │
                       │   (app/main.py, api/) │
                       └───────────┬───────────┘
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
          ┌─────────────┐  ┌──────────────┐  ┌──────────────┐
          │   Vision    │  │  RAG Engine  │  │  LLM Service │
          │  (analyzer) │  │ (rag/*)      │  │ (llm/*)      │
          └──────┬──────┘  └──────┬───────┘  └──────┬───────┘
                 │                │                 │
                 ▼                ▼                 ▼
          VisionResult   RetrievedEvidence[]   Grounded answer
                 │                │                 │
                 └────────────────┼─────────────────┘
                                  ▼
                     ┌────────────────────────┐
                     │  Claim Assistance      │
                     │  Engine (services/)    │
                     └───────────┬────────────┘
                                 ▼
                  ┌──────────────────────────────┐
                  │  SQLite (database/db.py)     │
                  │  + PDF report (reports/)     │
                  └──────────────────────────────┘
```

## Module Responsibilities

| Module | Responsibility |
|---|---|
| `app/vision/analyzer.py` | `CropDamageAnalyzer` — validate, preprocess, predict severity/confidence/symptoms from an image |
| `app/rag/loader.py` | Extract text from PDF/DOCX/TXT/MD, OCR hook for scanned pages |
| `app/rag/chunker.py` | Split cleaned text into overlapping chunks with metadata |
| `app/rag/vector_store.py` | TF-IDF semantic embedding + cosine-similarity search (persisted via pickle) |
| `app/rag/bm25_store.py` | BM25 keyword search |
| `app/rag/retriever.py` | Fuses semantic + keyword scores, then reranks |
| `app/rag/indexer.py` | Orchestrates loader → chunker → stores for a directory or single file |
| `app/llm/llm_service.py` | Live OpenAI-compatible call, or deterministic demo fallback |
| `app/services/claim_engine.py` | Builds the structured claim-assistance result |
| `app/reports/generator.py` | Renders the PDF report (ReportLab) |
| `app/database/db.py` | SQLite persistence of every assessment |
| `app/ocr/ocr_service.py` | Optional Tesseract OCR wrapper |
| `app/utils/files.py` | Filename sanitization, extension/size validation |

## Database Schema

Table `assessments`:

| Column | Type | Notes |
|---|---|---|
| assessment_id | TEXT PK | UUID hex |
| created_at | TEXT | ISO-8601 UTC |
| crop | TEXT | |
| location | TEXT | |
| crop_stage | TEXT | |
| description | TEXT | Farmer's free-text description |
| question | TEXT | Farmer's question |
| image_path | TEXT | Path to saved upload, nullable |
| vision_result_json | TEXT | Serialized `VisionResult` |
| retrieved_documents_json | TEXT | Serialized evidence metadata (+ preview text, scores) |
| rag_response | TEXT | Final LLM/demo answer text |
| report_path | TEXT | Set once a PDF has been generated |

## Swappable Interfaces (for future upgrades)

- **Vision**: subclass `BaseCropDamageAnalyzer` in `app/vision/analyzer.py`, implement `predict()`.
- **Embeddings**: replace internals of `TfidfVectorStore` in `app/rag/vector_store.py` — the
  `add()`/`search()` interface is unchanged, so nothing else needs to change.
- **Reranker**: replace `Reranker.rerank()` in `app/rag/retriever.py` with a cross-encoder call.
- **LLM**: `app/llm/llm_service.py` already supports any OpenAI-compatible endpoint via `.env`.
