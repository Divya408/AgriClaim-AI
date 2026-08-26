import React, { useState } from "react";
import DisclaimerBanner from "./DisclaimerBanner";
import { queryKnowledgeBase } from "../api";

export default function SourcesPanel() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const resp = await queryKnowledgeBase(question);
      setResult(resp);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl text-ink">Sources</h1>
        <p className="text-soil/70 mt-1">Ask the knowledge base a question directly and inspect the retrieved evidence.</p>
      </div>

      <DisclaimerBanner />

      <form onSubmit={handleSubmit} className="paper-card rounded-sm p-6 shadow-paper flex gap-3">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. What documents do I need to file a crop damage claim?"
          className="focus-ring flex-1 bg-paper border border-soil/25 rounded-sm px-3 py-2"
        />
        <button
          type="submit"
          disabled={loading}
          className="focus-ring bg-brick text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-brickLight transition-colors disabled:opacity-50"
        >
          {loading ? "Searching…" : "Search"}
        </button>
      </form>

      {error && <p className="font-mono text-xs text-brick">{error}</p>}

      {result && (
        <>
          <div className="paper-card rounded-sm p-6 shadow-paper">
            <h2 className="font-display text-xl text-ink mb-2">Answer</h2>
            <div className="font-mono text-[12.5px] leading-relaxed text-soil whitespace-pre-wrap">{result.answer}</div>
          </div>

          <div className="paper-card rounded-sm p-6 shadow-paper">
            <h2 className="font-display text-xl text-ink mb-3">Evidence &amp; Citations</h2>
            <div className="space-y-4">
              {result.evidence.map((ev, i) => (
                <div key={i} className="border-l-2 border-sage/60 pl-3">
                  <div className="font-mono text-[11px] text-sageDark">
                    [{i + 1}] {ev.document_name} · page {ev.page_number} · {ev.section}
                    {ev.topic ? ` · topic: ${ev.topic}` : ""}{ev.crop ? ` · crop: ${ev.crop}` : ""}
                  </div>
                  <p className="text-[12.5px] text-soil/80 mt-1">{ev.text}</p>
                  <div className="font-mono text-[10px] text-soil/40 mt-1">
                    semantic {ev.semantic_score.toFixed(3)} · keyword {ev.keyword_score.toFixed(3)} ·
                    fused {ev.fused_score.toFixed(3)} · rerank {ev.rerank_score.toFixed(3)}
                  </div>
                </div>
              ))}
              {result.evidence.length === 0 && (
                <p className="font-mono text-xs text-soil/60">No relevant evidence found for this query.</p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
