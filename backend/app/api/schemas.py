from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel


class VisionResultSchema(BaseModel):
    estimated_severity_percent: float
    confidence: float
    detected_symptoms: List[str]
    possible_cause: str
    method: str
    notes: str


class EvidenceSchema(BaseModel):
    document_name: str
    document_type: str
    page_number: int
    section: Optional[str]
    crop: Optional[str]
    topic: Optional[str]
    text: str
    semantic_score: float
    keyword_score: float
    fused_score: float
    rerank_score: float


class AnalyzeResponse(BaseModel):
    assessment_id: str
    vision: VisionResultSchema
    evidence: List[EvidenceSchema]
    llm_answer: str
    llm_mode: str
    required_documents: List[str]
    next_steps: List[str]
    insurance_guidance: str
    demo_mode: bool


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


class QueryResponse(BaseModel):
    answer: str
    llm_mode: str
    evidence: List[EvidenceSchema]


class IndexResponse(BaseModel):
    total_chunks: int
    documents: List[str]


class ReportRequest(BaseModel):
    assessment_id: str


class HealthResponse(BaseModel):
    status: str
    demo_mode: bool
    documents_indexed: int
    ocr_available: bool
