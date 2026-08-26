# AgriClaim AI

**A Multimodal Retrieval-Augmented Generative AI Framework for Crop Loss Assessment and Agricultural Insurance Claim Assistance**

> ⚠️ AgriClaim AI provides AI-assisted crop assessment and information retrieval. It does not
> provide official insurance approval, legal advice, or an official crop-loss assessment. Final
> eligibility and loss assessment must be verified by the concerned insurer or government
> authority.

---
## 🌐 Live Demo

- **App:** [https://agri-claim-ai-puce.vercel.app](https://agri-claim-ai-puce.vercel.app)
- **API docs:** [https://agriclaim-ai-backend.onrender.com/docs](https://agriclaim-ai-backend.onrender.com/docs)

Deployed as two services:
- Frontend (React + Vite) → [Vercel](https://vercel.com)
- Backend (FastAPI) → [Render](https://render.com) — free tier, running with a live LLM via [Groq](https://groq.com)'s OpenAI-compatible API.

> **Note:** The backend is on Render's free tier, which spins down after ~15 minutes of
> inactivity. The first request after a period of inactivity may take 30–60 seconds while the
> service wakes up — this is expected, not a bug.

---
## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Objectives](#objectives)
- [Features](#features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Folder Structure](#folder-structure)
- [Installation](#installation)
- [Environment Setup](#environment-setup)
- [Running Backend](#running-backend)
- [Running Frontend](#running-frontend)
- [Loading Documents](#loading-documents)
- [Building the Vector Database](#building-the-vector-database)
- [Running RAG](#running-rag)
- [Running Image Analysis](#running-image-analysis)
- [Generating Reports](#generating-reports)
- [Running Tests](#running-tests)
- [RAG Evaluation](#rag-evaluation)
- [Demo Mode](#demo-mode)
- [Connecting a Real LLM API](#connecting-a-real-llm-api)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Research Contribution](#research-contribution)
- [Presentation Guide](#presentation-guide)

---

## Project Overview

Farmers who experience crop damage often struggle to interpret policy documents, know what
qualifies for insurance assistance, and understand what documents/steps are required. AgriClaim
AI combines computer vision (crop image analysis), a hybrid Retrieval-Augmented Generation (RAG)
pipeline over agricultural/insurance/government documents, and an LLM (or deterministic demo
fallback) to produce an evidence-grounded, citation-backed claim-assistance report.

## Problem Statement

See the original brief — in short: information relevant to a farmer's crop-damage situation is
scattered across insurance policies, agricultural manuals, and government guidance, and farmers
lack an accessible way to connect a photo of damage with the right policy language and next steps.

## Objectives

1. Accept multimodal farmer input (image, text, optional voice).
2. Estimate **visible** crop damage severity from an image (explicitly not an official loss %).
3. Retrieve relevant evidence from a document knowledge base using **hybrid** (semantic + keyword)
   retrieval with reranking.
4. Generate an evidence-grounded, cited answer — never inventing policy clauses.
5. Produce a structured claim-assistance report (required documents, next steps, insurance
   guidance) and a downloadable PDF.

## Features

- Farmer dashboard: crop, location, crop stage, description, optional voice input, image upload, question.
- Computer vision module (`CropDamageAnalyzer`) with a documented, swappable interface.
- Full RAG pipeline: loader → cleaning → chunking → metadata → embeddings → hybrid retrieval → reranking → citations.
- OCR module (graceful no-op if Tesseract isn't installed).
- LLM module: real OpenAI-compatible API support **or** deterministic, evidence-only demo mode.
- Claim assistance engine: required documents, next steps, insurance guidance (never "approved/rejected").
- PDF report generation (ReportLab) with embedded image, citations, and disclaimer.
- SQLite persistence of every assessment.
- RAG evaluation script with retrieval + generation metrics.
- Automated test suite (17 tests) covering API, chunking, retrieval, reranking, vision, reports, errors.

## System Architecture

```
USER INPUT (image / text / voice)
        │
        ▼
IMAGE ANALYSIS (CropDamageAnalyzer) ──────────┐
        │                                     │
        ▼                                     │
TEXT/VOICE UNDERSTANDING (browser STT)         │
        │                                     │
        ▼                                     │
DOCUMENT RETRIEVAL                             │
  ├─ Semantic (TF-IDF vector store)            │
  └─ Keyword (BM25)                            │
        │                                     │
        ▼                                     │
HYBRID FUSION → RERANKING → Top-K evidence     │
        │                                     │
        ▼                                     ▼
        LLM GENERATION (evidence-grounded, cited) + Vision result
        │
        ▼
CLAIM ASSISTANCE ENGINE (documents, next steps, guidance)
        │
        ▼
PDF REPORT + SQLite record
```

See `docs/architecture.md`, `docs/rag_pipeline.md`, and `docs/project_documentation.md` for
diagrams and further detail.

## Technology Stack

| Layer | Choice |
|---|---|
| Frontend | React 19 + Vite, Tailwind CSS |
| Backend | Python 3.12 + FastAPI |
| Vision | Heuristic colour-analysis fallback (documented, swappable interface) |
| Embeddings | TF-IDF (scikit-learn) — see note below |
| Keyword retrieval | BM25 (`rank_bm25`) |
| Reranking | Lexical-overlap reranker (documented, swappable) |
| Vector storage | In-memory + pickle persistence (swap-in point for ChromaDB) |
| Database | SQLite |
| PDF generation | ReportLab |
| OCR | pytesseract (optional, graceful fallback) |

**Why TF-IDF instead of a neural sentence embedding?** This project runs in a sandboxed build
environment with network access limited to package registries (pypi/npm) — it cannot reach model
hubs like huggingface.co to download `sentence-transformers` models. Per the project brief's own
guidance ("if a sophisticated feature cannot realistically be implemented locally, create a
functional fallback and clearly document it"), the embedding layer uses TF-IDF vectors, which are
real, legitimate embeddings — just not deep-learning-based. The interface is isolated so you can
swap in `sentence-transformers` or ChromaDB later with no other code changes (see comments in
`backend/app/rag/vector_store.py`).

## Folder Structure

```
AgriClaim-AI/
├── frontend/                  React + Vite + Tailwind app
│   └── src/
│       ├── api.js             API client
│       └── components/        Dashboard, NewAssessment, KnowledgeBase, Sources, Reports
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI app entrypoint
│   │   ├── config.py          Environment-driven settings
│   │   ├── api/                routes.py, schemas.py
│   │   ├── vision/             analyzer.py (CropDamageAnalyzer)
│   │   ├── rag/                loader, chunker, vector_store, bm25_store, retriever, indexer
│   │   ├── llm/                llm_service.py (live + demo)
│   │   ├── ocr/                ocr_service.py
│   │   ├── reports/            generator.py (PDF)
│   │   ├── database/            db.py (SQLite)
│   │   └── utils/               files.py (validation/sanitization)
│   ├── data/documents/         Demo knowledge-base documents
│   ├── requirements.txt
│   └── evaluate_rag.py
├── tests/
│   └── test_agriclaim.py       17 automated tests
├── docs/
│   ├── architecture.md
│   ├── rag_pipeline.md
│   ├── setup.md
│   └── project_documentation.md
├── .env.example
└── README.md
```

## Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- (Optional) Tesseract OCR binary, for scanned-document support

### Windows setup

```bash
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

# Frontend (in a second terminal)
cd frontend
npm install
copy .env.example .env
```

### macOS / Linux setup

```bash
# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Frontend (in a second terminal)
cd frontend
npm install
cp .env.example .env
```

## Environment Setup

Edit `backend/.env` (see `.env.example` for the full list):

```env
LLM_API_KEY=            # leave empty for Demo Mode
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1
DEMO_MODE=true
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Edit `frontend/.env`:

```env
VITE_API_BASE=http://localhost:8000/api
```

## Running Backend

```bash
cd backend
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`. Interactive API docs: `http://localhost:8000/docs`.

## Running Frontend

```bash
cd frontend
npm run dev
```

Frontend runs at `http://localhost:5173`.

## Loading Documents

Demo documents are already in `backend/data/documents/`. To add your own, either:
- Drop PDF/DOCX/TXT/MD files directly into `backend/data/documents/`, or
- Use the **Knowledge Base** tab in the UI to upload a file (it is saved into the same folder).

Then rebuild the index (next section).

## Building the Vector Database

Via UI: **Knowledge Base → Rebuild index**.

Via API:
```bash
curl -X POST http://localhost:8000/api/rag/index
```

This re-chunks every supported file in `backend/data/documents/` and rebuilds both the TF-IDF
vector store and the BM25 index.

## Running RAG

Query directly via the **Sources** tab in the UI, or via API:
```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Can I get insurance help for waterlogged paddy?", "top_k": 5}'
```

## Running Image Analysis

Via UI: **New Assessment → upload an image → Analyze**. Via API:
```bash
curl -X POST http://localhost:8000/api/analyze/image -F "file=@/path/to/crop.jpg"
```

## Generating Reports

After running an assessment (UI or `/api/analyze`), click **Generate PDF report** in the results
panel, or via API:
```bash
curl -X POST http://localhost:8000/api/report/generate -F "assessment_id=<id>"
curl -O http://localhost:8000/api/report/download/<id>
```

## Running Tests

```bash
cd backend
python -m pytest ../tests -v
```

All 17 tests should pass (health, uploads, chunking, embeddings, hybrid retrieval, reranking,
image validation, full pipeline, PDF generation, error handling).

## RAG Evaluation

```bash
cd backend
python evaluate_rag.py
```

Prints Precision@K / Recall@K / Hit Rate for retrieval, and Context Relevance / Faithfulness /
Answer Relevance (lexical-overlap proxies, since evaluation runs fully offline in demo mode by
default) for generation.

## Demo Mode

`DEMO_MODE=true` (or simply leaving `LLM_API_KEY` empty) runs the system without any external API
calls: image analysis uses the heuristic vision analyzer, and the LLM module returns a
deterministic, clearly-labelled, evidence-only answer ("Demo mode — connect an LLM API for full
generative responses."). Every UI response makes this mode visible (see the sidebar mode badge).

## Connecting a Real LLM API

1. Set `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL` in `backend/.env`.
2. Set `DEMO_MODE=false`.
3. Restart the backend.

Any OpenAI-compatible chat-completions endpoint works. If the live call fails for any reason, the
system automatically falls back to demo mode for that response and says so explicitly.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Frontend can't reach backend | Check `VITE_API_BASE` and that `uvicorn` is running on the same port |
| CORS error in browser console | Add your frontend origin to `CORS_ORIGINS` in `backend/.env` |
| "No documents indexed" | Click **Rebuild index** on the Knowledge Base tab |
| OCR shows "unavailable" | Install Tesseract OCR and/or set `TESSERACT_CMD` — non-scanned PDFs still work without it |
| pip install errors on Windows | Ensure you're using Python 3.10+ and a fresh venv |

## Limitations

- A single image cannot determine official crop loss — this is a **visible severity estimate only**.
- AI predictions may contain errors; the vision module is a heuristic fallback, not a trained
  deep-learning classifier (see model card in `app/vision/analyzer.py`).
- Insurance eligibility depends on the farmer's actual policy conditions, not just retrieved demo text.
- Only the insurer/government authority makes final claim decisions.
- The knowledge base must be kept up to date with real, verified documents for real-world use.
- Demo documents bundled with this project are synthetic and clearly labelled — they are **not**
  official policies and must never be treated as such.
- The TF-IDF embedding and lexical reranker are lightweight, explainable fallbacks — see
  Technology Stack for how to upgrade them.

## Future Enhancements

- Swap TF-IDF for a neural embedding model (`sentence-transformers`) and a persistent ChromaDB store.
- Swap the lexical reranker for a cross-encoder (e.g. `ms-marco-MiniLM`).
- Replace the heuristic vision analyzer with a fine-tuned leaf-disease/damage classifier.
- Multi-user auth and per-farmer assessment history.
- Real-time collaborative review by an agricultural officer.

## Research Contribution

A multimodal architecture combining crop-image analysis with evidence-grounded retrieval from
agricultural and insurance documents to provide explainable claim assistance. Candidate research
questions (not evaluated with real experiments in this project — see `evaluate_rag.py` for a
starting harness):

1. Does hybrid retrieval improve agricultural-insurance information retrieval versus vector-only retrieval?
2. Does reranking improve the relevance of retrieved policy clauses?
3. Does evidence-grounded generation reduce unsupported claims, versus free generation?
4. Do multimodal inputs (image + text) improve the perceived usefulness of crop-loss assistance?

## Presentation Guide

For your final-year project demo, show (in this order):

1. **Dashboard** — system status, mode, indexed documents.
2. **New Assessment** — upload a crop photo, fill the form, click Analyze. Point out the severity
   gauge, the evidence citations with fused/rerank scores, and the "not an official assessment"
   language throughout.
3. **Sources** — run a direct query to show hybrid retrieval + citations working independently of
   the vision module.
4. **Generate PDF report** — download and open it to show the full structured output.
5. **Knowledge Base** — upload a new document and rebuild the index live.
6. Mention the **model card / documented fallbacks** (vision heuristic, TF-IDF embeddings, lexical
   reranker) as an example of honest, limitation-aware engineering — a strong point in an academic
   evaluation.
7. Run `python evaluate_rag.py` to show quantitative retrieval/generation metrics.
