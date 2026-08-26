# Setup Guide

This mirrors the Installation/Environment sections of the main README, with a bit more detail for
first-time setup.

## 1. Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- Windows (cmd): `.venv\Scripts\activate.bat`
- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install dependencies:
```bash
pip install -r requirements.txt
```

Copy environment config:
```bash
cp .env.example .env      # macOS/Linux
copy .env.example .env    # Windows
```

Leave `LLM_API_KEY` empty to run in Demo Mode (recommended for first run / grading demo).

Start the server:
```bash
uvicorn app.main:app --reload
```

Verify: open `http://localhost:8000/api/health` — you should see `{"status": "ok", ...}`.

Index the bundled demo documents:
```bash
curl -X POST http://localhost:8000/api/rag/index
```

## 2. Frontend

In a second terminal:
```bash
cd frontend
npm install
cp .env.example .env      # macOS/Linux
copy .env.example .env    # Windows
npm run dev
```

Open `http://localhost:5173`.

## 3. Optional: OCR

Only needed for scanned (image-only) PDF documents. Non-scanned PDFs, DOCX, TXT, and MD work
without this step.

- Windows: install from https://github.com/UB-Mannheim/tesseract/wiki, then set
  `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `backend/.env` if it isn't on PATH.
- macOS: `brew install tesseract`
- Linux: `sudo apt-get install tesseract-ocr`

## 4. Optional: Connect a real LLM

Set in `backend/.env`:
```env
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1
DEMO_MODE=false
```

Restart the backend. Any OpenAI-compatible endpoint (OpenAI, Azure OpenAI gateway, local
OpenAI-compatible server, etc.) works as long as it exposes `/chat/completions`.

## 5. Run Tests

```bash
cd backend
python -m pytest ../tests -v
```

## 6. Run Evaluation

```bash
cd backend
python evaluate_rag.py
```
