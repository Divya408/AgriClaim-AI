"""
OCR service (modular).

Uses pytesseract if the Tesseract binary is available on the host system.
If it is not installed, OCR is disabled gracefully and callers are told so
via `is_ocr_available()` — the rest of the pipeline continues to work with
non-scanned (text-based) documents.

To enable real OCR on your machine:
  - Windows: install Tesseract-OCR (https://github.com/UB-Mannheim/tesseract/wiki)
    and ensure `tesseract.exe` is on PATH, or set TESSERACT_CMD env var.
  - Linux: `sudo apt-get install tesseract-ocr`
  - macOS: `brew install tesseract`
"""
from __future__ import annotations

import io
import os
import shutil
from typing import Optional

_TESSERACT_AVAILABLE = None


def is_ocr_available() -> bool:
    global _TESSERACT_AVAILABLE
    if _TESSERACT_AVAILABLE is None:
        cmd = os.getenv("TESSERACT_CMD")
        if cmd and os.path.exists(cmd):
            _TESSERACT_AVAILABLE = True
        else:
            _TESSERACT_AVAILABLE = shutil.which("tesseract") is not None
    return _TESSERACT_AVAILABLE


def ocr_image_bytes(image_bytes: Optional[bytes], note: str = "") -> str:
    """
    Run OCR on raw image bytes. Returns extracted text, or an empty string
    plus a clearly labelled placeholder if OCR is unavailable / input is None.
    """
    if image_bytes is None or not is_ocr_available():
        return f"[OCR UNAVAILABLE — {note or 'no OCR engine installed on this system'}]"
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:  # pragma: no cover - defensive
        return f"[OCR FAILED: {e}]"
