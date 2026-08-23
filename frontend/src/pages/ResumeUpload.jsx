import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function ResumeUpload({ onReady }) {
  const [roles, setRoles] = useState([]);
  const [role, setRole] = useState("");
  const [file, setFile] = useState(null);
  const [candidate, setCandidate] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getRoles()
      .then((r) => {
        setRoles(r.roles);
        setRole(r.roles[0] || "");
      })
      .catch((e) => setError(e.message));
  }, []);

  async function handleUpload() {
    if (!file) {
      setError("Please choose a resume file (.pdf or .txt).");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const result = await api.uploadResume(file);
      setCandidate(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleStart() {
    if (!candidate) return;
    setError("");
    setLoading(true);
    try {
      const session = await api.startInterview(candidate.candidate_id, role);
      onReady(candidate, session);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      {error && <div className="error-box">{error}</div>}

      <label>Target role</label>
      <select value={role} onChange={(e) => setRole(e.target.value)}>
        {roles.map((r) => (
          <option key={r} value={r}>
            {r}
          </option>
        ))}
      </select>

      <label>Resume (.pdf or .txt)</label>
      <input
        type="file"
        accept=".pdf,.txt"
        onChange={(e) => {
          setFile(e.target.files[0]);
          setCandidate(null);
        }}
      />

      {!candidate && (
        <button onClick={handleUpload} disabled={loading}>
          {loading ? "Parsing..." : "Upload & Parse Resume"}
        </button>
      )}

      {candidate && (
        <>
          <label style={{ marginTop: 20 }}>Extracted skills</label>
          <div style={{ marginBottom: 20 }}>
            {candidate.extracted_skills.length === 0 && (
              <span style={{ color: "var(--muted)", fontSize: 13 }}>
                No known skills matched -- the interview will use general role questions.
              </span>
            )}
            {candidate.extracted_skills.map((s) => (
              <span className="skill-chip" key={s}>
                {s}
              </span>
            ))}
          </div>
          <button onClick={handleStart} disabled={loading}>
            {loading ? "Starting..." : "Start Interview"}
          </button>
        </>
      )}
    </div>
  );
}
