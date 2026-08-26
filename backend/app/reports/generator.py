"""
Generates the downloadable PDF claim-assistance report.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, ListFlowable, ListItem
)

from app.config import settings
from app.services.claim_engine import ClaimAssistanceResult

DISCLAIMER = (
    "AI-generated assistance only. This report does not constitute an official "
    "insurance assessment or claim approval. Final eligibility and loss assessment "
    "must be determined by the concerned insurer or government authority."
)


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="AgriTitle", fontSize=20, leading=24, spaceAfter=6, textColor=colors.HexColor("#1b5e20")))
    styles.add(ParagraphStyle(name="AgriHeading", fontSize=13, leading=16, spaceBefore=14, spaceAfter=6, textColor=colors.HexColor("#2e7d32")))
    styles.add(ParagraphStyle(name="AgriBody", fontSize=10, leading=14))
    styles.add(ParagraphStyle(name="AgriDisclaimer", fontSize=9, leading=12, textColor=colors.HexColor("#8a5300")))
    return styles


def generate_pdf_report(
    assessment_id: str,
    result: ClaimAssistanceResult,
    image_path: str | None,
    output_path: str,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    styles = _styles()
    doc = SimpleDocTemplate(output_path, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    story = []

    story.append(Paragraph("AgriClaim AI — Crop Loss Assessment & Claim Assistance Report", styles["AgriTitle"]))
    story.append(Paragraph(
        f"Assessment ID: {assessment_id} &nbsp;&nbsp;|&nbsp;&nbsp; Generated: "
        f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        styles["AgriBody"],
    ))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Crop Information", styles["AgriHeading"]))
    info_table = Table(
        [
            ["Crop", result.crop],
            ["Location", result.location],
            ["Crop stage", result.crop_stage],
            ["Farmer's description", result.description],
            ["Farmer's question", result.question],
        ],
        colWidths=[4 * cm, 12 * cm],
    )
    info_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8f5e9")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story.append(info_table)

    if image_path and os.path.exists(image_path):
        story.append(Spacer(1, 10))
        story.append(Paragraph("Uploaded Crop Image", styles["AgriHeading"]))
        try:
            story.append(RLImage(image_path, width=9 * cm, height=9 * cm, kind="proportional"))
        except Exception:
            story.append(Paragraph("(Image could not be embedded)", styles["AgriBody"]))

    story.append(Paragraph("AI Visual Assessment", styles["AgriHeading"]))
    story.append(Paragraph(
        f"<b>Estimated visible damage severity:</b> {result.vision.estimated_severity_percent}% "
        f"(this is an AI estimate, not an official crop-loss percentage)<br/>"
        f"<b>Confidence:</b> {result.vision.confidence}<br/>"
        f"<b>Possible cause:</b> {result.vision.possible_cause}<br/>"
        f"<b>Detected visual symptoms:</b> {', '.join(result.vision.detected_symptoms)}",
        styles["AgriBody"],
    ))

    story.append(Paragraph("Evidence-Grounded Guidance", styles["AgriHeading"]))
    story.append(Paragraph(result.llm_answer.replace("\n", "<br/>"), styles["AgriBody"]))

    story.append(Paragraph("Insurance Guidance", styles["AgriHeading"]))
    story.append(Paragraph(result.insurance_guidance, styles["AgriBody"]))

    story.append(Paragraph("Required Documents (based on retrieved evidence)", styles["AgriHeading"]))
    story.append(ListFlowable(
        [ListItem(Paragraph(d, styles["AgriBody"])) for d in result.required_documents],
        bulletType="bullet",
    ))

    story.append(Paragraph("Recommended Next Steps", styles["AgriHeading"]))
    story.append(ListFlowable(
        [ListItem(Paragraph(s, styles["AgriBody"])) for s in result.next_steps],
        bulletType="1",
    ))

    story.append(Paragraph("Retrieved Evidence & Citations", styles["AgriHeading"]))
    if result.evidence:
        for i, ev in enumerate(result.evidence, start=1):
            meta = ev.chunk.metadata
            story.append(Paragraph(
                f"<b>[{i}] {meta.get('document_name')}</b> — page {meta.get('page_number')}, "
                f"section: {meta.get('section')} (fused score {ev.fused_score}, "
                f"rerank score {ev.rerank_score})<br/>{ev.chunk.text[:500]}"
                f"{'...' if len(ev.chunk.text) > 500 else ''}",
                styles["AgriBody"],
            ))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No relevant evidence was retrieved for this query.", styles["AgriBody"]))

    story.append(Spacer(1, 16))
    story.append(Paragraph(DISCLAIMER, styles["AgriDisclaimer"]))

    doc.build(story)
    return output_path
