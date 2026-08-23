import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Summary({ sessionId, onRestart }) {
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getResults(sessionId).then(setResults).catch((e) => setError(e.message));
  }, [sessionId]);

  if (error) return <div className="error-box">{error}</div>;
  if (!results) return <div className="card">Loading summary...</div>;

  const { insights, topic_coverage, qa_history, role, candidate_skills } = results;

  return (
    <div>
      <div className="card" style={{ marginBottom: 20 }}>
        <label>Role</label>
        <div style={{ marginBottom: 16, fontSize: 16, fontWeight: 600 }}>{role}</div>

        <label>Candidate skills considered</label>
        <div style={{ marginBottom: 20 }}>
          {candidate_skills.map((s) => (
            <span className="skill-chip" key={s}>
              {s}
            </span>
          ))}
        </div>

        <div className="insights-grid">
          <div className="insight-box">
            <div className="value">
              {insights.questions_answered}/{insights.total_questions}
            </div>
            <div className="label">Questions answered</div>
          </div>
          <div className="insight-box">
            <div className="value">{Math.round(insights.avg_answer_depth_score * 100)}%</div>
            <div className="label">Avg. answer depth</div>
          </div>
          <div className="insight-box">
            <div className="value">{Math.round(insights.avg_context_grounding_score * 100)}%</div>
            <div className="label">Avg. context grounding</div>
          </div>
          <div className="insight-box">
            <div className="value">{Object.keys(topic_coverage).length}</div>
            <div className="label">Topics covered</div>
          </div>
        </div>

        <label>Topic coverage</label>
        {Object.entries(topic_coverage).map(([topic, c]) => (
          <div className="coverage-row" key={topic}>
            <span>{topic}</span>
            <span>
              {c.answered}/{c.asked} answered
            </span>
          </div>
        ))}
      </div>

      <div className="card">
        <label style={{ marginBottom: 12 }}>Full transcript</label>
        {qa_history.map((item) => (
          <div className="summary-item" key={item.order_index}>
            <div className="topic">{item.topic}</div>
            <div className="q">{item.question}</div>
            <div className="a">{item.answer}</div>
          </div>
        ))}
      </div>

      <div style={{ marginTop: 20 }}>
        <button onClick={onRestart}>Start New Interview</button>
      </div>
    </div>
  );
}
