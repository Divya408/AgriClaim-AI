"""
Chunking + metadata extraction for the RAG pipeline.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

CHUNK_SIZE_WORDS = 180
CHUNK_OVERLAP_WORDS = 30


@dataclass
class Chunk:
    chunk_id: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def _split_words(text: str) -> List[str]:
    return text.split()


def chunk_page_text(
    text: str,
    document_id: str,
    document_name: str,
    document_type: str,
    page_number: int,
    source: str,
    crop: Optional[str] = None,
    topic: Optional[str] = None,
    section: Optional[str] = None,
) -> List[Chunk]:
    words = _split_words(text)
    if not words:
        return []

    chunks: List[Chunk] = []
    start = 0
    idx_on_page = 0
    while start < len(words):
        end = min(start + CHUNK_SIZE_WORDS, len(words))
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)
        idx_on_page += 1

        # crude section header detection: an ALL CAPS-ish or numbered leading line
        detected_section = section
        first_line = chunk_text.split("\n")[0][:60]
        if detected_section is None and re.match(r"^([A-Z][A-Z \-]{4,}|[0-9]+\.)", first_line):
            detected_section = first_line.strip()

        chunks.append(
            Chunk(
                chunk_id=str(uuid.uuid4()),
                text=chunk_text,
                metadata={
                    "document_id": document_id,
                    "document_name": document_name,
                    "document_type": document_type,
                    "source": source,
                    "page_number": page_number,
                    "section": detected_section or f"chunk-{idx_on_page}",
                    "crop": crop,
                    "topic": topic,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            )
        )
        if end == len(words):
            break
        start = end - CHUNK_OVERLAP_WORDS
    return chunks


def infer_topic_and_crop(text: str) -> tuple[Optional[str], Optional[str]]:
    """Very small heuristic keyword tagger used purely for demo metadata quality."""
    t = text.lower()
    topic = None
    for kw, label in [
        ("flood", "flood_damage"),
        ("waterlog", "flood_damage"),
        ("drought", "drought_stress"),
        ("pest", "pest_damage"),
        ("disease", "crop_disease"),
        ("nutrient", "nutrient_deficiency"),
        ("claim", "insurance_claim"),
        ("policy", "insurance_policy"),
        ("document", "documentation_requirements"),
        ("notification", "claim_notification"),
    ]:
        if kw in t:
            topic = label
            break

    crop = None
    for kw in ["paddy", "rice", "wheat", "cotton", "sugarcane", "maize", "groundnut", "banana", "pulses"]:
        if kw in t:
            crop = kw
            break
    return topic, crop
