"""
Modular LLM service.

- If LLM_API_KEY is set AND DEMO_MODE is false, calls an OpenAI-compatible
  chat completions endpoint (LLM_BASE_URL / LLM_MODEL from .env).
- Otherwise, runs in DEMO MODE: a deterministic, template-based generator
  that still (a) only uses the retrieved evidence passed to it, (b) never
  invents policy clauses, (c) explicitly says when evidence is insufficient,
  and (d) clearly separates AI estimate from official decision — matching
  the RAG prompting rules in the project brief.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import requests

from app.config import settings
from app.rag.retriever import RetrievedEvidence

SYSTEM_PROMPT = """You are AgriClaim AI, an assistant that helps farmers understand crop \
damage and possible agricultural insurance claim guidance. Rules you MUST follow:
1. Only use the provided retrieved evidence when discussing policy or document facts.
2. Never invent policy clauses, numbers, or sources not present in the evidence.
3. If the evidence is insufficient to answer, say so explicitly.
4. Clearly separate agricultural knowledge from insurance-specific rules.
5. Clearly separate the AI's visual estimate from any official assessment.
6. NEVER state that a claim is approved or rejected — only that certain \
information "may be relevant" and that final eligibility is decided by the \
insurer/authority.
7. Cite the source document (and page/section) for every factual claim drawn \
from evidence."""


@dataclass
class LLMResponse:
    answer: str
    mode: str  # "live" or "demo"


def _format_evidence_block(evidence: List[RetrievedEvidence]) -> str:
    lines = []
    for i, ev in enumerate(evidence, start=1):
        meta = ev.chunk.metadata
        lines.append(
            f"[{i}] Source: {meta.get('document_name')} (page {meta.get('page_number')}, "
            f"section: {meta.get('section')})\n{ev.chunk.text}\n"
        )
    return "\n".join(lines)


def is_live_mode() -> bool:
    return bool(settings.LLM_API_KEY) and not settings.DEMO_MODE


def _call_live_llm(question: str, evidence: List[RetrievedEvidence], vision_summary: str) -> str:
    evidence_block = _format_evidence_block(evidence)
    user_prompt = f"""Farmer's question: {question}

AI visual assessment summary (crop image analysis):
{vision_summary}

Retrieved evidence (numbered, cite by [n]):
{evidence_block}

Write a clear, evidence-grounded answer for the farmer following all system rules."""

    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 800,
    }
    resp = requests.post(f"{settings.LLM_BASE_URL}/chat/completions", json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _demo_answer(question: str, evidence: List[RetrievedEvidence], vision_summary: str) -> str:
    if not evidence:
        return (
            "Demo mode — connect an LLM API for full generative responses.\n\n"
            "No sufficiently relevant evidence was retrieved from the knowledge base for this "
            "question. I cannot provide a grounded answer without evidence. You may try "
            "rephrasing your question, or upload/add a relevant policy or guidance document."
        )

    parts = [
        "Demo mode — connect an LLM API for full generative responses. "
        "The response below is generated deterministically from retrieved evidence only "
        "(no external LLM call was made).\n",
        f"**Your question:** {question}\n",
    ]
    if vision_summary:
        parts.append(f"**AI visual assessment:** {vision_summary}\n")

    parts.append("**Evidence-grounded findings:**")
    for i, ev in enumerate(evidence, start=1):
        meta = ev.chunk.metadata
        snippet = ev.chunk.text.strip().split("\n")[0][:220]
        parts.append(
            f"{i}. {snippet}{'...' if len(ev.chunk.text) > 220 else ''} "
            f"[Source: {meta.get('document_name')}, page {meta.get('page_number')}, "
            f"section: {meta.get('section')}]"
        )

    parts.append(
        "\nThis information may be relevant to your situation. It does not constitute an "
        "official insurance approval or rejection — final eligibility must be verified by "
        "the insurer or the concerned agricultural/government authority."
    )
    return "\n".join(parts)


def generate_answer(question: str, evidence: List[RetrievedEvidence], vision_summary: str = "") -> LLMResponse:
    if is_live_mode():
        try:
            answer = _call_live_llm(question, evidence, vision_summary)
            return LLMResponse(answer=answer, mode="live")
        except Exception as e:
            fallback = _demo_answer(question, evidence, vision_summary)
            return LLMResponse(
                answer=f"[Live LLM call failed: {e}. Falling back to demo mode.]\n\n{fallback}",
                mode="demo",
            )
    return LLMResponse(answer=_demo_answer(question, evidence, vision_summary), mode="demo")
