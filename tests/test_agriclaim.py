"""
Automated tests for AgriClaim AI backend.
Run with:  cd backend && python -m pytest ../tests -v
"""
import io
import os
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.main import app  # noqa: E402
from app.rag.chunker import chunk_page_text, infer_topic_and_crop  # noqa: E402
from app.rag.vector_store import TfidfVectorStore  # noqa: E402
from app.rag.bm25_store import BM25Store  # noqa: E402
from app.rag.retriever import HybridRetriever  # noqa: E402
from app.vision.analyzer import CropDamageAnalyzer, ImageValidationError  # noqa: E402

client = TestClient(app)


# ---------- API health ----------

def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "demo_mode" in data


# ---------- Document upload ----------

def test_document_upload_rejects_bad_extension():
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("malware.exe", b"not a document", "application/octet-stream")},
    )
    assert resp.status_code == 400


def test_document_upload_accepts_txt():
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("note.txt", b"DEMO DOCUMENT - test content about flood damage", "text/plain")},
    )
    assert resp.status_code == 200
    assert resp.json()["filename"].endswith(".txt")


# ---------- Chunking ----------

def test_chunking_produces_metadata():
    text = "Flood damage causes waterlogging in paddy fields. " * 40
    chunks = chunk_page_text(
        text=text, document_id="doc1", document_name="test.txt",
        document_type="txt", page_number=1, source="test.txt",
    )
    assert len(chunks) >= 1
    for c in chunks:
        assert c.metadata["document_name"] == "test.txt"
        assert c.metadata["page_number"] == 1
        assert "created_at" in c.metadata


def test_infer_topic_and_crop():
    topic, crop = infer_topic_and_crop("Heavy flood waterlogging damaged the paddy crop")
    assert topic == "flood_damage"
    assert crop == "paddy"


# ---------- Embedding / vector store ----------

def test_vector_store_search(tmp_path):
    store = TfidfVectorStore(str(tmp_path / "vs.pkl"))
    chunks = chunk_page_text(
        "Flood and waterlogging damage severely affected the paddy crop this season.",
        "doc1", "policy.txt", "txt", 1, "policy.txt",
    )
    store.rebuild(chunks)
    results = store.search("flood waterlogging damage", top_k=3)
    assert len(results) >= 1
    assert results[0].score > 0


# ---------- Retrieval (BM25 + hybrid + reranking) ----------

def test_hybrid_retrieval_and_reranking(tmp_path):
    chunks = chunk_page_text(
        "Drought stress causes leaf curling and yellowing in wheat crops.",
        "doc1", "agri.txt", "txt", 1, "agri.txt",
    ) + chunk_page_text(
        "Flood related waterlogging damage requires notification to the insurer within the period.",
        "doc2", "policy.txt", "txt", 1, "policy.txt",
    )
    vs = TfidfVectorStore(str(tmp_path / "vs2.pkl"))
    vs.rebuild(chunks)
    bm25 = BM25Store()
    bm25.rebuild(chunks)
    retriever = HybridRetriever(vs, bm25)

    results = retriever.retrieve("flood waterlogging insurer notification", top_k=2)
    assert len(results) >= 1
    # the flood/policy chunk should outrank the drought chunk for this flood-specific query
    assert "policy.txt" == results[0].chunk.metadata["document_name"]
    assert results[0].rerank_score >= results[-1].rerank_score


# ---------- Image validation ----------

def _make_test_jpeg_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), color=(80, 140, 60)).save(buf, format="JPEG")
    return buf.getvalue()


def test_image_validation_rejects_bad_extension():
    analyzer = CropDamageAnalyzer()
    with pytest.raises(ImageValidationError):
        analyzer.validate(b"fakecontent", "photo.gif")


def test_image_validation_rejects_corrupt_file():
    analyzer = CropDamageAnalyzer()
    with pytest.raises(ImageValidationError):
        analyzer.validate(b"not an actual image", "photo.jpg")


def test_image_validation_accepts_valid_jpeg():
    analyzer = CropDamageAnalyzer()
    img = analyzer.validate(_make_test_jpeg_bytes(), "photo.jpg")
    assert img.size == (100, 100)


def test_vision_prediction_returns_bounded_values():
    analyzer = CropDamageAnalyzer()
    img = analyzer.validate(_make_test_jpeg_bytes(), "photo.jpg")
    result = analyzer.predict(img)
    assert 0 <= result.estimated_severity_percent <= 100
    assert 0 <= result.confidence <= 1
    assert len(result.detected_symptoms) >= 1


def test_analyze_image_endpoint():
    resp = client.post(
        "/api/analyze/image",
        files={"file": ("photo.jpg", _make_test_jpeg_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "estimated_severity_percent" in data


# ---------- Full analyze + report generation (error handling & happy path) ----------

def test_full_analyze_without_image():
    resp = client.post(
        "/api/analyze",
        data={
            "crop": "Paddy",
            "location": "Tamil Nadu",
            "crop_stage": "Flowering",
            "description": "Heavy rain occurred for three days and many plants are damaged.",
            "question": "Can I get insurance assistance for this damage?",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["vision"]["estimated_severity_percent"] == 0.0
    assert "assessment_id" in data


def test_full_analyze_with_image_and_report():
    resp = client.post(
        "/api/analyze",
        data={
            "crop": "Paddy",
            "location": "Tamil Nadu",
            "crop_stage": "Flowering",
            "description": "Heavy rain occurred for three days and many plants are damaged.",
            "question": "Can I get insurance assistance for this damage?",
        },
        files={"image": ("photo.jpg", _make_test_jpeg_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 200
    assessment_id = resp.json()["assessment_id"]

    report_resp = client.post("/api/report/generate", data={"assessment_id": assessment_id})
    assert report_resp.status_code == 200
    download_url = report_resp.json()["download_url"]

    dl_resp = client.get(download_url)
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"] == "application/pdf"
    assert len(dl_resp.content) > 500  # a real, non-trivial PDF was produced


def test_report_generate_missing_assessment_returns_404():
    resp = client.post("/api/report/generate", data={"assessment_id": "does-not-exist"})
    assert resp.status_code == 404


def test_analyze_rejects_invalid_image_gracefully():
    resp = client.post(
        "/api/analyze",
        data={"crop": "Paddy"},
        files={"image": ("bad.jpg", b"not really an image", "image/jpeg")},
    )
    assert resp.status_code == 400


def test_query_endpoint_with_empty_kb_does_not_crash(monkeypatch):
    resp = client.post("/api/query", json={"question": "some unrelated nonsense query zzqx", "top_k": 3})
    assert resp.status_code == 200
    assert "answer" in resp.json()
