"""
Claim Assistance Engine: combines vision result + RAG evidence + LLM answer
into the structured result described in the project brief.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from app.vision.analyzer import VisionResult
from app.rag.retriever import RetrievedEvidence
from app.llm.llm_service import generate_answer, LLMResponse


DOC_CHECKLIST_KEYWORDS = {
    "land": "Proof of land ownership / tenancy",
    "aadhaar": "Government identity proof (e.g. Aadhaar)",
    "bank": "Bank account details",
    "photograph": "Dated photographs of the damaged field",
    "sowing": "Sowing / crop registration certificate",
    "intimation": "Filled claim intimation form",
    "assessment": "Prior loss-assessment report, if available",
}


@dataclass
class ClaimAssistanceResult:
    crop: str
    location: str
    crop_stage: str
    description: str
    question: str
    vision: VisionResult
    evidence: List[RetrievedEvidence]
    llm_answer: str
    llm_mode: str
    required_documents: List[str] = field(default_factory=list)
    next_steps: List[str] = field(default_factory=list)
    insurance_guidance: str = ""


def _derive_required_documents(evidence: List[RetrievedEvidence]) -> List[str]:
    found = []
    combined_text = " ".join(ev.chunk.text.lower() for ev in evidence)
    for kw, label in DOC_CHECKLIST_KEYWORDS.items():
        if kw in combined_text and label not in found:
            found.append(label)
    if not found:
        found.append(
            "No specific document list found in retrieved evidence — consult your insurer/"
            "agriculture office for the exact required documents."
        )
    return found


def _derive_next_steps(vision: VisionResult, evidence: List[RetrievedEvidence]) -> List[str]:
    steps = [
        "Photograph the damaged field clearly, ideally with a visible date/timestamp.",
        "Note the date the damage was first observed and the suspected cause.",
    ]
    if evidence:
        steps.append(
            "Report the damage to your insurer/agriculture office within the notification "
            "period referenced in the retrieved policy evidence (see citations below)."
        )
    else:
        steps.append(
            "Contact your insurer/agriculture office directly to confirm the exact "
            "notification period, since no matching policy evidence was retrieved."
        )
    steps.append("Gather the required documents listed below before filing your claim.")
    steps.append(
        "Request a field-level inspection/loss assessment from an authorized surveyor or "
        "agricultural officer — this AI tool cannot replace that official assessment."
    )
    return steps


def _derive_insurance_guidance(evidence: List[RetrievedEvidence]) -> str:
    if not evidence:
        return (
            "No directly relevant insurance policy evidence was found in the knowledge base "
            "for this query. This does not mean you are ineligible — please consult your "
            "insurer or the concerned government authority directly."
        )
    return (
        "The retrieved evidence below may be relevant to your situation. This information "
        "does not constitute an official insurance decision. Final eligibility must be "
        "verified and approved by your insurer or the concerned government authority."
    )


def build_claim_assistance(
    crop: str,
    location: str,
    crop_stage: str,
    description: str,
    question: str,
    vision: VisionResult,
    evidence: List[RetrievedEvidence],
) -> ClaimAssistanceResult:
    vision_summary = (
        f"Estimated visible damage severity: {vision.estimated_severity_percent}% "
        f"(confidence {vision.confidence}). Possible cause: {vision.possible_cause} "
        f"Detected symptoms: {'; '.join(vision.detected_symptoms)}."
    )
    combined_question = question or "Can I get insurance assistance for this damage?"
    llm_resp: LLMResponse = generate_answer(combined_question, evidence, vision_summary)

    return ClaimAssistanceResult(
        crop=crop,
        location=location,
        crop_stage=crop_stage,
        description=description,
        question=combined_question,
        vision=vision,
        evidence=evidence,
        llm_answer=llm_resp.answer,
        llm_mode=llm_resp.mode,
        required_documents=_derive_required_documents(evidence),
        next_steps=_derive_next_steps(vision, evidence),
        insurance_guidance=_derive_insurance_guidance(evidence),
    )
