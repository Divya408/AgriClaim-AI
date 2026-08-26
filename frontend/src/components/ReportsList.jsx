import React, { useEffect, useState } from "react";
import DisclaimerBanner from "./DisclaimerBanner";
import { listAssessments, generateReport, reportDownloadUrl } from "../api";

export default function ReportsList() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  const refresh = () => listAssessments().then(setItems).catch((e) => setError(e.message));

  useEffect(() => { refresh(); }, []);

  const handleGenerate = async (id) => {
    setBusyId(id);
    try {
      await generateReport(id);
      refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl text-ink">Reports</h1>
        <p className="text-soil/70 mt-1">Past assessments recorded in this session's database.</p>
      </div>

      <DisclaimerBanner />

      {error && <p className="font-mono text-xs text-brick">{error}</p>}

      <div className="paper-card rounded-sm shadow-paper divide-y divide-soil/10">
        {items.length === 0 && (
          <p className="p-6 font-mono text-xs text-soil/60">No assessments yet — run one from "New Assessment".</p>
        )}
        {items.map((it) => (
          <div key={it.assessment_id} className="p-5 flex items-center justify-between gap-4">
            <div>
              <div className="font-display text-lg text-ink">{it.crop || "Untitled crop"} {it.location ? `· ${it.location}` : ""}</div>
              <div className="font-mono text-[11px] text-soil/60">{it.question}</div>
              <div className="font-mono text-[10px] text-soil/40 mt-1">{it.created_at} · {it.assessment_id.slice(0, 8)}</div>
            </div>
            {it.has_report ? (
              <a
                href={reportDownloadUrl(it.assessment_id)}
                className="focus-ring shrink-0 bg-wheat text-paper font-medium px-4 py-2 rounded-sm hover:bg-wheatLight transition-colors text-sm"
              >
                Download PDF
              </a>
            ) : (
              <button
                onClick={() => handleGenerate(it.assessment_id)}
                disabled={busyId === it.assessment_id}
                className="focus-ring shrink-0 bg-sageDark text-paper font-medium px-4 py-2 rounded-sm hover:bg-sage transition-colors text-sm disabled:opacity-50"
              >
                {busyId === it.assessment_id ? "Generating…" : "Generate report"}
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
