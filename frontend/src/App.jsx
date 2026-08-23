import { useState } from "react";
import ResumeUpload from "./pages/ResumeUpload.jsx";
import Interview from "./pages/Interview.jsx";
import Summary from "./pages/Summary.jsx";

// Stages: "upload" -> "interview" -> "summary"
export default function App() {
  const [stage, setStage] = useState("upload");
  const [candidate, setCandidate] = useState(null); // {candidate_id, extracted_skills, resume_preview}
  const [session, setSession] = useState(null); // {session_id, role, total_questions}

  const stages = ["upload", "interview", "summary"];
  const stageIndex = stages.indexOf(stage);

  return (
    <div className="app-shell">
      <div className="header">
        <h1>AI-Powered Candidate Screening</h1>
        <p>Resume-aware, RAG-grounded technical interview simulator</p>
      </div>

      <div className="stage-bar">
        {stages.map((s, i) => (
          <div
            key={s}
            className={`stage-dot ${i < stageIndex ? "done" : i === stageIndex ? "active" : ""}`}
          />
        ))}
      </div>

      {stage === "upload" && (
        <ResumeUpload
          onReady={(candidateData, sessionData) => {
            setCandidate(candidateData);
            setSession(sessionData);
            setStage("interview");
          }}
        />
      )}

      {stage === "interview" && session && (
        <Interview
          session={session}
          onComplete={() => setStage("summary")}
        />
      )}

      {stage === "summary" && session && (
        <Summary
          sessionId={session.session_id}
          onRestart={() => {
            setCandidate(null);
            setSession(null);
            setStage("upload");
          }}
        />
      )}
    </div>
  );
}
