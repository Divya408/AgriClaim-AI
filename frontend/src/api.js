const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

async function handle(resp) {
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const data = await resp.json();
      detail = data.detail || JSON.stringify(data);
    } catch (_) {
      /* ignore parse errors */
    }
    throw new Error(detail);
  }
  return resp.json();
}

export async function getHealth() {
  const resp = await fetch(`${API_BASE}/health`);
  return handle(resp);
}

export async function indexDocuments() {
  const resp = await fetch(`${API_BASE}/rag/index`, { method: "POST" });
  return handle(resp);
}

export async function getSources() {
  const resp = await fetch(`${API_BASE}/sources`);
  return handle(resp);
}

export async function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  const resp = await fetch(`${API_BASE}/documents/upload`, { method: "POST", body: form });
  return handle(resp);
}

export async function analyzeImage(file) {
  const form = new FormData();
  form.append("file", file);
  const resp = await fetch(`${API_BASE}/analyze/image`, { method: "POST", body: form });
  return handle(resp);
}

export async function analyze({ crop, location, cropStage, description, question, imageFile }) {
  const form = new FormData();
  form.append("crop", crop || "");
  form.append("location", location || "");
  form.append("crop_stage", cropStage || "");
  form.append("description", description || "");
  form.append("question", question || "");
  if (imageFile) form.append("image", imageFile);
  const resp = await fetch(`${API_BASE}/analyze`, { method: "POST", body: form });
  return handle(resp);
}

export async function queryKnowledgeBase(question, topK = 5) {
  const resp = await fetch(`${API_BASE}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k: topK }),
  });
  return handle(resp);
}

export async function generateReport(assessmentId) {
  const form = new FormData();
  form.append("assessment_id", assessmentId);
  const resp = await fetch(`${API_BASE}/report/generate`, { method: "POST", body: form });
  return handle(resp);
}

export function reportDownloadUrl(assessmentId) {
  return `${API_BASE}/report/download/${assessmentId}`;
}

export async function listAssessments() {
  const resp = await fetch(`${API_BASE}/assessments`);
  return handle(resp);
}
