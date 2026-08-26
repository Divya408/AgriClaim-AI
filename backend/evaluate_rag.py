"""
Simple RAG evaluation script.

Usage:
    cd backend
    python evaluate_rag.py

Computes:
  Retrieval : Precision@K, Recall@K, Hit Rate
  Generation: Context relevance, Faithfulness, Answer relevance
              (heuristic/lexical-overlap proxies — see notes below; this is
              a demo-scale evaluation harness, not a benchmark-grade one)
"""
from __future__ import annotations

import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import settings
from app.rag.indexer import get_rag_index
from app.llm.llm_service import generate_answer

# A tiny hand-labelled evaluation set: (question, expected_relevant_documents)
EVAL_SET = [
    {
        "question": "My paddy field is waterlogged after heavy rain, can I get insurance help?",
        "expected_documents": {"demo_insurance_policy.txt", "demo_agricultural_knowledge.txt"},
    },
    {
        "question": "What documents do I need to file a crop damage claim?",
        "expected_documents": {"demo_insurance_policy.txt", "demo_government_guidance.txt"},
    },
    {
        "question": "My wheat leaves are yellowing and curling, what could be the cause?",
        "expected_documents": {"demo_agricultural_knowledge.txt"},
    },
    {
        "question": "How does the government reporting workflow work for disaster crop loss?",
        "expected_documents": {"demo_government_guidance.txt"},
    },
]

TOP_K = 5


def _tokenize(text: str):
    return set(re.findall(r"[a-zA-Z0-9]+", text.lower()))


def precision_recall_hit(retrieved_docs, expected_docs):
    retrieved_set = set(retrieved_docs)
    tp = len(retrieved_set & expected_docs)
    precision = tp / len(retrieved_set) if retrieved_set else 0.0
    recall = tp / len(expected_docs) if expected_docs else 0.0
    hit = 1.0 if tp > 0 else 0.0
    return precision, recall, hit


def context_relevance(question: str, evidence_texts: list[str]) -> float:
    """Lexical-overlap proxy: fraction of question terms present across retrieved context."""
    q_terms = _tokenize(question)
    if not q_terms:
        return 0.0
    context_terms = set()
    for t in evidence_texts:
        context_terms |= _tokenize(t)
    return len(q_terms & context_terms) / len(q_terms)


def faithfulness(answer: str, evidence_texts: list[str]) -> float:
    """Lexical-overlap proxy: fraction of answer's content terms grounded in retrieved evidence."""
    answer_terms = _tokenize(answer)
    if not answer_terms:
        return 0.0
    context_terms = set()
    for t in evidence_texts:
        context_terms |= _tokenize(t)
    return len(answer_terms & context_terms) / len(answer_terms)


def answer_relevance(question: str, answer: str) -> float:
    q_terms = _tokenize(question)
    a_terms = _tokenize(answer)
    if not q_terms:
        return 0.0
    return len(q_terms & a_terms) / len(q_terms)


def main():
    print("=" * 70)
    print("AgriClaim AI — RAG Evaluation Report")
    print("=" * 70)

    rag = get_rag_index()
    if rag.vector_store.is_empty():
        print(f"Indexing demo documents from {settings.DOCUMENTS_DIR} ...")
        rag.index_directory(settings.DOCUMENTS_DIR)
    print(f"Indexed chunks: {len(rag.vector_store.chunks)}\n")

    precisions, recalls, hits = [], [], []
    ctx_relevances, faithfulnesses, ans_relevances = [], [], []

    for i, item in enumerate(EVAL_SET, start=1):
        question = item["question"]
        expected = item["expected_documents"]

        evidence = rag.retriever.retrieve(question, top_k=TOP_K)
        retrieved_docs = [ev.chunk.metadata["document_name"] for ev in evidence]
        evidence_texts = [ev.chunk.text for ev in evidence]

        p, r, h = precision_recall_hit(retrieved_docs, expected)
        precisions.append(p)
        recalls.append(r)
        hits.append(h)

        llm_resp = generate_answer(question, evidence)
        cr = context_relevance(question, evidence_texts)
        f = faithfulness(llm_resp.answer, evidence_texts)
        ar = answer_relevance(question, llm_resp.answer)
        ctx_relevances.append(cr)
        faithfulnesses.append(f)
        ans_relevances.append(ar)

        print(f"[{i}] Q: {question}")
        print(f"    Retrieved docs : {retrieved_docs}")
        print(f"    Expected docs  : {sorted(expected)}")
        print(f"    Precision@{TOP_K}: {p:.2f}  Recall@{TOP_K}: {r:.2f}  Hit: {h:.0f}")
        print(f"    Context relevance: {cr:.2f}  Faithfulness: {f:.2f}  Answer relevance: {ar:.2f}")
        print()

    def avg(lst):
        return sum(lst) / len(lst) if lst else 0.0

    print("-" * 70)
    print("AGGREGATE METRICS")
    print("-" * 70)
    print("Retrieval:")
    print(f"  Precision@{TOP_K} : {avg(precisions):.3f}")
    print(f"  Recall@{TOP_K}    : {avg(recalls):.3f}")
    print(f"  Hit Rate       : {avg(hits):.3f}")
    print("Generation:")
    print(f"  Context relevance : {avg(ctx_relevances):.3f}")
    print(f"  Faithfulness      : {avg(faithfulnesses):.3f}")
    print(f"  Answer relevance  : {avg(ans_relevances):.3f}")
    print()
    print("NOTE: Generation metrics use lexical-overlap proxies rather than an")
    print("LLM-judge, since this evaluation is designed to run fully offline in")
    print("demo mode. If a live LLM API is configured, these proxies can be")
    print("replaced with an LLM-as-judge evaluation for higher fidelity.")


if __name__ == "__main__":
    main()
