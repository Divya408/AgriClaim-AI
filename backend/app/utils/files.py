from __future__ import annotations

import os
import re
import uuid

from fastapi import UploadFile, HTTPException

from app.config import settings


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename)
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return base[-150:] or "file"


def save_upload(file: UploadFile, subdir: str, allowed_ext: set[str]) -> str:
    ext = os.path.splitext(file.filename.lower())[1]
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'. Allowed: {sorted(allowed_ext)}")

    dest_dir = os.path.join(settings.UPLOAD_DIR, subdir)
    os.makedirs(dest_dir, exist_ok=True)

    safe_name = f"{uuid.uuid4().hex}_{sanitize_filename(file.filename)}"
    dest_path = os.path.join(dest_dir, safe_name)

    size = 0
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    with open(dest_path, "wb") as out:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                out.close()
                os.remove(dest_path)
                raise HTTPException(status_code=413, detail=f"File exceeds max size of {settings.MAX_UPLOAD_MB} MB")
            out.write(chunk)

    if size == 0:
        os.remove(dest_path)
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    return dest_path
