import React, { useEffect, useState } from "react";
import DisclaimerBanner from "./DisclaimerBanner";
import { getHealth, getSources } from "../api";

export default function Dashboard({ onNavigate }) {
  const [health, setHealth] = useState(null);
  const [sources, setSources] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getHealth().then(setHealth).catch((e) => setError(e.message));
    getSources().then(setSources).catch(() => {});
  }, []);

  const stat = (label, value) => (
    <div className="paper-card rounded-sm px-5 py-4 shadow-paper">
      <div className="font-mono text-[10px] uppercase tracking-wider text-soil/60">{label}</div>
      <div className="font-display text-2xl text-ink mt-1">{value}</div>
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl text-ink">Field Overview</h1>
        <p className="text-soil/70 mt-1">
          A working record of crop assessments, retrieved evidence, and claim-assistance reports.
        </p>
      </div>

      <DisclaimerBanner />

      {error && (
        <div className="paper-card border-l-4 !border-l-brick px-5 py-3 rounded-sm text-brick font-mono text-xs">
          Backend not reachable: {error}. Make sure the FastAPI server is running (see README).
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {stat("System status", health ? health.status : "checking…")}
        {stat("Documents indexed", sources ? sources.documents.length : "—")}
        {stat("Mode", health ? (health.demo_mode ? "Demo" : "Live LLM") : "—")}
      </div>

      <div className="paper-card rounded-sm p-6 shadow-paper">
        <h2 className="font-display text-xl text-ink mb-3">How this works</h2>
        <ol className="space-y-2 font-mono text-[13px] text-soil leading-relaxed list-decimal list-inside">
          <li>Upload a crop image and describe the damage in the New Assessment tab.</li>
          <li>The vision module estimates visible damage severity from the image.</li>
          <li>The RAG engine retrieves relevant clauses from policy, agricultural, and government documents.</li>
          <li>An evidence-grounded answer is generated, with citations to source and page.</li>
          <li>Download a claim-assistance report (PDF) to bring to your insurer or agriculture office.</li>
        </ol>
        <button
          onClick={() => onNavigate("assessment")}
          className="focus-ring mt-5 bg-sageDark text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-sage transition-colors"
        >
          Start a new assessment →
        </button>
      </div>

      {sources && sources.documents.length > 0 && (
        <div className="paper-card rounded-sm p-6 shadow-paper">
          <h2 className="font-display text-xl text-ink mb-3">Knowledge base</h2>
          <ul className="font-mono text-[12px] text-soil/80 space-y-1">
            {sources.documents.map((d) => (
              <li key={d}>· {d}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
