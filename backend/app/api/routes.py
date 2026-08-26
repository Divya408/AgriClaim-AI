from __future__ import annotations

import os
import uuid
from dataclasses import asdict

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from app.config import settings
from app.vision.analyzer import get_analyzer, ImageValidationError
from app.rag.indexer import get_rag_index
from app.services.claim_engine import build_claim_assistance
from app.reports.generator import generate_pdf_report
from app.database import db
from app.ocr.ocr_service import is_ocr_available
from app.api.schemas import (
    AnalyzeResponse, VisionResultSchema, EvidenceSchema, QueryRequest, QueryResponse,
    IndexResponse, HealthResponse,
)
from app.utils.files import save_upload

router = APIRouter()


def _evidence_to_schema(evidence_list) -> list[EvidenceSchema]:
    out = []
    for ev in evidence_list:
        meta = ev.chunk.metadata
        out.append(EvidenceSchema(
            document_name=meta.get("document_name"),
            document_type=meta.get("document_type"),
            page_number=meta.get("page_number"),
            section=meta.get("section"),
            crop=meta.get("crop"),
            topic=meta.get("topic"),
            text=ev.chunk.text,
            semantic_score=round(ev.semantic_score, 4),
            keyword_score=round(ev.keyword_score, 4),
            fused_score=ev.fused_score,
            rerank_score=ev.rerank_score,
        ))
    return out


@router.get("/health", response_model=HealthResponse)
def health():
    rag = get_rag_index()
    return HealthResponse(
        status="ok",
        demo_mode=settings.DEMO_MODE or not settings.LLM_API_KEY,
        documents_indexed=len(rag.vector_store.chunks),
        ocr_available=is_ocr_available(),
    )


@router.post("/documents/upload")
def upload_document(file: UploadFile = File(...)):
    path = save_upload(file, "documents", settings.ALLOWED_DOC_EXT)
    return {"path": path, "filename": os.path.basename(path)}


@router.post("/rag/index", response_model=IndexResponse)
def index_documents():
    rag = get_rag_index()
    count = rag.index_directory(settings.DOCUMENTS_DIR)
    stats = rag.stats()
    return IndexResponse(total_chunks=stats["total_chunks"], documents=stats["documents"])


@router.post("/analyze/image")
def analyze_image(file: UploadFile = File(...)):
    analyzer = get_analyzer()
    content = file.file.read()
    try:
        image = analyzer.validate(content, file.filename)
    except ImageValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result = analyzer.predict(image)
    return asdict(result)


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    crop: str = Form(...),
    location: str = Form(""),
    crop_stage: str = Form(""),
    description: str = Form(""),
    question: str = Form(""),
    image: UploadFile | None = File(None),
):
    rag = get_rag_index()
    if rag.vector_store.is_empty():
        rag.index_directory(settings.DOCUMENTS_DIR)

    analyzer = get_analyzer()
    image_path = None
    if image is not None and image.filename:
        content = image.file.read()
        try:
            pil_image = analyzer.validate(content, image.filename)
        except ImageValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))
        image_path = os.path.join(settings.UPLOAD_DIR, "images", f"{uuid.uuid4().hex}_{os.path.basename(image.filename)}")
        os.makedirs(os.path.dirname(image_path), exist_ok=True)
        pil_image.save(image_path)
        vision_result = analyzer.predict(pil_image)
    else:
        from app.vision.analyzer import VisionResult
        vision_result = VisionResult(
            estimated_severity_percent=0.0,
            confidence=0.0,
            detected_symptoms=["No image was uploaded — visual assessment skipped."],
            possible_cause="Not applicable (no image provided).",
        )

    query_text = " ".join(filter(None, [crop, description, question]))
    evidence = rag.retriever.retrieve(query_text, top_k=5)

    result = build_claim_assistance(
        crop=crop, location=location, crop_stage=crop_stage,
        description=description, question=question,
        vision=vision_result, evidence=evidence,
    )

    assessment_id = uuid.uuid4().hex
    db.save_assessment(
        assessment_id=assessment_id,
        crop=crop, location=location, crop_stage=crop_stage,
        description=description, question=result.question,
        image_path=image_path,
        vision_result=asdict(vision_result),
        retrieved_documents=[
            {**ev.chunk.metadata, "_preview_text": ev.chunk.text,
             "_fused_score": ev.fused_score, "_rerank_score": ev.rerank_score}
            for ev in evidence
        ],
        rag_response=result.llm_answer,
    )

    return AnalyzeResponse(
        assessment_id=assessment_id,
        vision=VisionResultSchema(**asdict(vision_result)),
        evidence=_evidence_to_schema(evidence),
        llm_answer=result.llm_answer,
        llm_mode=result.llm_mode,
        required_documents=result.required_documents,
        next_steps=result.next_steps,
        insurance_guidance=result.insurance_guidance,
        demo_mode=(result.llm_mode == "demo"),
    )


@router.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    rag = get_rag_index()
    if rag.vector_store.is_empty():
        rag.index_directory(settings.DOCUMENTS_DIR)
    evidence = rag.retriever.retrieve(req.question, top_k=req.top_k)
    from app.llm.llm_service import generate_answer
    resp = generate_answer(req.question, evidence)
    return QueryResponse(answer=resp.answer, llm_mode=resp.mode, evidence=_evidence_to_schema(evidence))


@router.get("/sources")
def sources():
    rag = get_rag_index()
    return rag.stats()


@router.get("/assessments")
def assessments():
    records = db.list_assessments(limit=50)
    return [
        {
            "assessment_id": r["assessment_id"],
            "created_at": r["created_at"],
            "crop": r["crop"],
            "location": r["location"],
            "question": r["question"],
            "has_report": bool(r["report_path"]),
        }
        for r in records
    ]


@router.post("/report/generate")
def report_generate(assessment_id: str = Form(...)):
    record = db.get_assessment(assessment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Assessment not found")

    # Reconstruct a minimal ClaimAssistanceResult-like object for the PDF from stored data.
    import json
    from app.vision.analyzer import VisionResult
    from app.rag.chunker import Chunk
    from app.rag.retriever import RetrievedEvidence
    from app.services.claim_engine import ClaimAssistanceResult, _derive_required_documents, _derive_next_steps, _derive_insurance_guidance

    vision_data = json.loads(record["vision_result_json"])
    vision = VisionResult(**vision_data)

    docs_meta = json.loads(record["retrieved_documents_json"])
    evidence = []
    for meta in docs_meta:
        preview_text = meta.pop("_preview_text", "")
        fused = meta.pop("_fused_score", 0.0)
        rerank = meta.pop("_rerank_score", 0.0)
        chunk = Chunk(chunk_id=str(uuid.uuid4()), text=preview_text, metadata=meta)
        evidence.append(RetrievedEvidence(chunk=chunk, semantic_score=0, keyword_score=0, fused_score=fused, rerank_score=rerank))

    result = ClaimAssistanceResult(
        crop=record["crop"], location=record["location"], crop_stage=record["crop_stage"],
        description=record["description"], question=record["question"],
        vision=vision, evidence=evidence, llm_answer=record["rag_response"], llm_mode="stored",
        required_documents=_derive_required_documents(evidence),
        next_steps=_derive_next_steps(vision, evidence),
        insurance_guidance=_derive_insurance_guidance(evidence),
    )

    report_path = os.path.join(settings.REPORTS_DIR, f"{assessment_id}.pdf")
    generate_pdf_report(assessment_id, result, record["image_path"], report_path)
    db.update_report_path(assessment_id, report_path)
    return {"report_path": report_path, "download_url": f"/api/report/download/{assessment_id}"}


@router.get("/report/download/{assessment_id}")
def report_download(assessment_id: str):
    report_path = os.path.join(settings.REPORTS_DIR, f"{assessment_id}.pdf")
    if not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Report not found. Generate it first via /report/generate.")
    return FileResponse(report_path, media_type="application/pdf", filename=f"AgriClaim_Report_{assessment_id}.pdf")
