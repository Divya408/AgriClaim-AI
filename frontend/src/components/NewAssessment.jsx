import React, { useRef, useState } from "react";
import DisclaimerBanner from "./DisclaimerBanner";
import SeverityGauge from "./SeverityGauge";
import { analyze, generateReport, reportDownloadUrl } from "../api";

const CROP_STAGES = ["Sowing", "Vegetative", "Flowering", "Grain fill / fruiting", "Harvest-ready"];

function useSpeechToText(onResult) {
  const recognitionRef = useRef(null);
  const [listening, setListening] = useState(false);
  const [supported] = useState(() => "webkitSpeechRecognition" in window || "SpeechRecognition" in window);

  const start = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    const rec = new SpeechRecognition();
    rec.lang = "en-IN";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (e) => {
      const text = e.results[0][0].transcript;
      onResult(text);
    };
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    recognitionRef.current = rec;
    rec.start();
    setListening(true);
  };

  const stop = () => {
    recognitionRef.current?.stop();
    setListening(false);
  };

  return { supported, listening, start, stop };
}

export default function NewAssessment() {
  const [crop, setCrop] = useState("Paddy");
  const [location, setLocation] = useState("");
  const [cropStage, setCropStage] = useState("Flowering");
  const [description, setDescription] = useState("");
  const [question, setQuestion] = useState("Can I get insurance assistance for this damage?");
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [reportUrl, setReportUrl] = useState(null);
  const [generatingReport, setGeneratingReport] = useState(false);

  const speech = useSpeechToText((text) => setDescription((d) => (d ? `${d} ${text}` : text)));

  const handleImageChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    setReportUrl(null);
    try {
      const resp = await analyze({ crop, location, cropStage, description, question, imageFile });
      setResult(resp);
    } catch (err) {
      setError(err.message || "Analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!result) return;
    setGeneratingReport(true);
    try {
      await generateReport(result.assessment_id);
      setReportUrl(reportDownloadUrl(result.assessment_id));
    } catch (err) {
      setError(err.message || "Report generation failed.");
    } finally {
      setGeneratingReport(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl text-ink">New Assessment</h1>
        <p className="text-soil/70 mt-1">Describe the damage, add a photo if you have one, and ask your question.</p>
      </div>

      <DisclaimerBanner />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleSubmit} className="paper-card rounded-sm p-6 shadow-paper space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <label className="block">
              <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Crop</span>
              <input
                value={crop}
                onChange={(e) => setCrop(e.target.value)}
                className="focus-ring mt-1 w-full bg-paper border border-soil/25 rounded-sm px-3 py-2"
                placeholder="Paddy"
                required
              />
            </label>
            <label className="block">
              <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Location</span>
              <input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="focus-ring mt-1 w-full bg-paper border border-soil/25 rounded-sm px-3 py-2"
                placeholder="Tamil Nadu"
              />
            </label>
          </div>

          <label className="block">
            <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Crop stage</span>
            <select
              value={cropStage}
              onChange={(e) => setCropStage(e.target.value)}
              className="focus-ring mt-1 w-full bg-paper border border-soil/25 rounded-sm px-3 py-2"
            >
              {CROP_STAGES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </label>

          <label className="block">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Description of damage</span>
              {speech.supported && (
                <button
                  type="button"
                  onClick={speech.listening ? speech.stop : speech.start}
                  className={`focus-ring text-[11px] font-mono px-2 py-1 rounded-sm border ${
                    speech.listening ? "bg-brick text-paper border-brick" : "border-soil/30 text-soil/70 hover:bg-paper"
                  }`}
                >
                  {speech.listening ? "● Listening…" : "🎙 Voice input"}
                </button>
              )}
            </div>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={4}
              className="focus-ring mt-1 w-full bg-paper border border-soil/25 rounded-sm px-3 py-2"
              placeholder="Heavy rain occurred for three days and many plants are damaged."
            />
          </label>

          <label className="block">
            <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Your question</span>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="focus-ring mt-1 w-full bg-paper border border-soil/25 rounded-sm px-3 py-2"
            />
          </label>

          <label className="block">
            <span className="font-mono text-[11px] uppercase tracking-wide text-soil/60">Crop image (optional)</span>
            <input
              type="file"
              accept="image/jpeg,image/jpg,image/png"
              onChange={handleImageChange}
              className="focus-ring mt-1 w-full text-sm"
            />
            {imagePreview && (
              <img src={imagePreview} alt="Uploaded crop preview" className="mt-3 rounded-sm border border-soil/20 max-h-48 object-cover" />
            )}
          </label>

          {error && <p className="text-brick font-mono text-xs">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="focus-ring w-full bg-brick text-paper font-medium py-3 rounded-sm hover:bg-brickLight transition-colors disabled:opacity-50"
          >
            {loading ? "Analyzing…" : "Analyze"}
          </button>
        </form>

        <div className="space-y-6">
          {!result && (
            <div className="paper-card rounded-sm p-6 shadow-paper text-soil/60 font-mono text-sm h-full flex items-center justify-center text-center">
              Results will appear here after you run an analysis.
            </div>
          )}

          {result && (
            <>
              <div className="paper-card rounded-sm p-6 shadow-paper flex flex-col items-center">
                <h2 className="font-display text-xl text-ink self-start mb-2">AI Visual Assessment</h2>
                <SeverityGauge percent={result.vision.estimated_severity_percent} confidence={result.vision.confidence} />
                <p className="font-mono text-xs text-soil/70 mt-3 text-center">{result.vision.possible_cause}</p>
                <ul className="font-mono text-[11px] text-soil/60 mt-2 space-y-1 self-start">
                  {result.vision.detected_symptoms.map((s, i) => <li key={i}>· {s}</li>)}
                </ul>
                <p className="text-[10px] text-soil/40 font-mono mt-3 self-start">{result.vision.notes}</p>
              </div>

              <div className="paper-card rounded-sm p-6 shadow-paper">
                <h2 className="font-display text-xl text-ink mb-2">Evidence-Grounded Guidance</h2>
                <div className="font-mono text-[12.5px] leading-relaxed text-soil whitespace-pre-wrap">{result.llm_answer}</div>
              </div>

              <div className="paper-card rounded-sm p-6 shadow-paper">
                <h2 className="font-display text-xl text-ink mb-2">Retrieved Evidence</h2>
                <div className="space-y-3">
                  {result.evidence.map((ev, i) => (
                    <div key={i} className="border-l-2 border-sage/60 pl-3">
                      <div className="font-mono text-[11px] text-sageDark">
                        [{i + 1}] {ev.document_name} · page {ev.page_number} · {ev.section}
                      </div>
                      <p className="text-[12.5px] text-soil/80 mt-1">{ev.text.slice(0, 220)}{ev.text.length > 220 ? "…" : ""}</p>
                      <div className="font-mono text-[10px] text-soil/40 mt-1">
                        fused {ev.fused_score.toFixed(3)} · rerank {ev.rerank_score.toFixed(3)}
                      </div>
                    </div>
                  ))}
                  {result.evidence.length === 0 && (
                    <p className="font-mono text-xs text-soil/60">No relevant evidence retrieved for this query.</p>
                  )}
                </div>
              </div>

              <div className="paper-card rounded-sm p-6 shadow-paper">
                <h2 className="font-display text-xl text-ink mb-2">Required Documents</h2>
                <ul className="font-mono text-[12.5px] text-soil space-y-1">
                  {result.required_documents.map((d, i) => <li key={i}>· {d}</li>)}
                </ul>
              </div>

              <div className="paper-card rounded-sm p-6 shadow-paper">
                <h2 className="font-display text-xl text-ink mb-2">Recommended Next Steps</h2>
                <ol className="font-mono text-[12.5px] text-soil space-y-1 list-decimal list-inside">
                  {result.next_steps.map((s, i) => <li key={i}>{s}</li>)}
                </ol>
              </div>

              <div className="paper-card rounded-sm p-6 shadow-paper">
                <h2 className="font-display text-xl text-ink mb-2">Claim Report</h2>
                <p className="font-mono text-[12px] text-soil/70 mb-3">{result.insurance_guidance}</p>
                {!reportUrl ? (
                  <button
                    onClick={handleGenerateReport}
                    disabled={generatingReport}
                    className="focus-ring bg-sageDark text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-sage transition-colors disabled:opacity-50"
                  >
                    {generatingReport ? "Generating…" : "Generate PDF report"}
                  </button>
                ) : (
                  <a
                    href={reportUrl}
                    className="focus-ring inline-block bg-wheat text-paper font-medium px-5 py-2.5 rounded-sm hover:bg-wheatLight transition-colors"
                  >
                    Download report (PDF) ↓
                  </a>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
