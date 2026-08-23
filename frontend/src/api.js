const rawBase = import.meta.env.VITE_API_BASE_URL || "/api";
const BASE = rawBase.replace(/\/+$/, "");

async function handle(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  getRoles: () => fetch(`${BASE}/roles`).then(handle),

  uploadResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${BASE}/candidates/upload-resume`, { method: "POST", body: form }).then(handle);
  },

  startInterview: (candidate_id, role) =>
    fetch(`${BASE}/interview/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ candidate_id, role }),
    }).then(handle),

  submitAnswer: (session_id, question_id, answer_text) =>
    fetch(`${BASE}/interview/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id, question_id, answer_text }),
    }).then(handle),

  transcribeAudio: (blob) => {
    const filename = `answer-${Date.now()}.webm`;
    const file = new File([blob], filename, { type: blob.type || "audio/webm" });
    const form = new FormData();
    form.append("file", file);
    return fetch(`${BASE}/interview/transcribe-audio`, { method: "POST", body: form }).then(handle);
  },

  getResults: (session_id) => fetch(`${BASE}/results/${session_id}`).then(handle),
};
