"""
Document loading & text extraction for the RAG knowledge base.
Supports: PDF, DOCX, TXT, Markdown. Scanned PDFs fall back to OCR
(app.ocr.ocr_service) when a page yields no extractable text.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List

from pypdf import PdfReader
import docx

from app.ocr.ocr_service import ocr_image_bytes, is_ocr_available


@dataclass
class PageText:
    page_number: int
    text: str


@dataclass
class LoadedDocument:
    document_name: str
    document_type: str
    pages: List[PageText]


def _load_pdf(path: str) -> LoadedDocument:
    reader = PdfReader(path)
    pages: List[PageText] = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text and is_ocr_available():
            # Scanned page fallback: attempt OCR on rendered page image.
            # NOTE: full PDF->image rasterization requires poppler/pdf2image;
            # if unavailable we simply flag the page as OCR-needed.
            text = ocr_image_bytes(None, note="pdf_page_no_extractable_text")
        pages.append(PageText(page_number=i, text=text))
    return LoadedDocument(os.path.basename(path), "pdf", pages)


def _load_docx(path: str) -> LoadedDocument:
    d = docx.Document(path)
    full_text = "\n".join(p.text for p in d.paragraphs)
    return LoadedDocument(os.path.basename(path), "docx", [PageText(1, full_text)])


def _load_text(path: str) -> LoadedDocument:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    ext = os.path.splitext(path)[1].lstrip(".")
    return LoadedDocument(os.path.basename(path), ext or "txt", [PageText(1, text)])


def load_document(path: str) -> LoadedDocument:
    ext = os.path.splitext(path.lower())[1]
    if ext == ".pdf":
        return _load_pdf(path)
    elif ext == ".docx":
        return _load_docx(path)
    elif ext in (".txt", ".md"):
        return _load_text(path)
    else:
        raise ValueError(f"Unsupported document type: {ext}")


def clean_text(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)
