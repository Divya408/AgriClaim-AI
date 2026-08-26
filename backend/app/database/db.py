"""
SQLite persistence for assessments.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Optional, Any, Dict

from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS assessments (
    assessment_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    crop TEXT,
    location TEXT,
    crop_stage TEXT,
    description TEXT,
    question TEXT,
    image_path TEXT,
    vision_result_json TEXT,
    retrieved_documents_json TEXT,
    rag_response TEXT,
    report_path TEXT
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.DATABASE_URL)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)  # idempotent (CREATE TABLE IF NOT EXISTS) — safe to run on every connection
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.execute(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def save_assessment(
    assessment_id: str,
    crop: str,
    location: str,
    crop_stage: str,
    description: str,
    question: str,
    image_path: Optional[str],
    vision_result: Dict[str, Any],
    retrieved_documents: list,
    rag_response: str,
    report_path: Optional[str] = None,
):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO assessments
            (assessment_id, created_at, crop, location, crop_stage, description, question,
             image_path, vision_result_json, retrieved_documents_json, rag_response, report_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                assessment_id,
                datetime.now(timezone.utc).isoformat(),
                crop, location, crop_stage, description, question,
                image_path,
                json.dumps(vision_result),
                json.dumps(retrieved_documents),
                rag_response,
                report_path,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def update_report_path(assessment_id: str, report_path: str):
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE assessments SET report_path = ? WHERE assessment_id = ?",
            (report_path, assessment_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_assessment(assessment_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM assessments WHERE assessment_id = ?", (assessment_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_assessments(limit: int = 50):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM assessments ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
