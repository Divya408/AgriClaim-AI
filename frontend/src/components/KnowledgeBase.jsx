import React, { useEffect, useState } from "react";
import DisclaimerBanner from "./DisclaimerBanner";
import { getSources, indexDocuments, uploadDocument } from "../api";

export default function KnowledgeBase() {
  const [sources, setSources] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const refresh = () => getSources().then(setSources).catch((e) => setError(e.message));

  useEffect(() => { refresh(); }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await uploadDocument(file);
      setMessage(`Uploaded ${file.name}. Click "Rebuild index" to include it in retrieval.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  const handleIndex = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const resp = await indexDocuments();
      setMessage(`Indexed ${resp.total_chunks} chunks across ${resp.documents.length} document(s).`);
      refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl text-ink">Knowledge Base</h1>
        <p className="text-soil/70 mt-1">
          Upload insurance policies, agricultural manuals, or government guidance. Supported: PDF, DOCX, TXT, Markdown.
        </p>
      </div>

      <DisclaimerBanner />

      <div className="paper-card rounded-sm p-6 shadow-paper space-y-4">
        <div className="flex flex-wrap gap-3 items-center">
          <label className="focus-ring cursor-pointer bg-sageDark text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-sage transition-colors">
            Upload document
            <input type="file" accept=".pdf,.docx,.txt,.md" onChange={handleUpload} className="hidden" disabled={busy} />
          </label>
          <button
            onClick={handleIndex}
            disabled={busy}
            className="focus-ring bg-brick text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-brickLight transition-colors disabled:opacity-50"
          >
            {busy ? "Working…" : "Rebuild index"}
          </button>
        </div>
        {message && <p className="font-mono text-xs text-sageDark">{message}</p>}
        {error && <p className="font-mono text-xs text-brick">{error}</p>}
        <p className="font-mono text-[11px] text-soil/50">
          Uploaded files are validated for extension, size, and readability before being added
          to <code>/backend/data/documents</code>. Rebuilding the index re-chunks all documents
          and refreshes both the semantic (TF-IDF) and keyword (BM25) retrievers.
        </p>
      </div>

      <div className="paper-card rounded-sm p-6 shadow-paper">
        <h2 className="font-display text-xl text-ink mb-3">Indexed Documents</h2>
        {sources && sources.total_chunks > 0 ? (
          <>
            <p className="font-mono text-xs text-soil/60 mb-3">{sources.total_chunks} chunks total</p>
            <ul className="font-mono text-[13px] text-soil space-y-1">
              {sources.documents.map((d) => (
                <li key={d} className="flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-sage" /> {d}
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p className="font-mono text-xs text-soil/60">
            No documents indexed yet. Click "Rebuild index" to index the demo documents bundled with this project.
          </p>
        )}
      </div>
    </div>
  );
}
