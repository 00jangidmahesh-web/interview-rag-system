import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

export default function Interview({ session, onComplete }) {
  const [question, setQuestion] = useState(session.question);
  const [answer, setAnswer] = useState("");
  const [progress, setProgress] = useState(`1/${session.total_questions}`);
  const [loading, setLoading] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [transcriptPreview, setTranscriptPreview] = useState("");
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [error, setError] = useState("");
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);

  useEffect(() => {
    if (!isRecording) return;
    const intervalId = window.setInterval(() => {
      setRecordingSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(intervalId);
  }, [isRecording]);

  useEffect(() => {
    return () => {
      mediaRecorderRef.current?.stop();
    };
  }, []);

  async function handleSubmit() {
    if (!answer.trim()) {
      setError("Please write an answer before continuing.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const result = await api.submitAnswer(session.session_id, question.question_id, answer);
      setProgress(result.progress);
      if (result.status === "completed") {
        onComplete();
      } else {
        setQuestion(result.next_question);
        setAnswer("");
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleVoiceCapture() {
    if (isRecording) {
      mediaRecorderRef.current?.stop();
      return;
    }

    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error("This browser does not support microphone recording.");
      }
      if (typeof MediaRecorder === "undefined") {
        throw new Error("MediaRecorder is not supported in this browser.");
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/mp4";
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      mediaRecorderRef.current = recorder;
      audioChunksRef.current = [];
      setRecordingSeconds(0);
      setTranscriptPreview("");

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) audioChunksRef.current.push(event.data);
      };

      recorder.onstop = async () => {
        try {
          const blob = new Blob(audioChunksRef.current, { type: mimeType || "audio/webm" });
          if (blob.size === 0) {
            throw new Error("No audio was captured.");
          }
          setLoading(true);
          const result = await api.transcribeAudio(blob);
          const transcript = result.transcript?.trim();
          if (!transcript) {
            setError("No speech was detected. Please try again.");
            setTranscriptPreview("");
            return;
          }
          setTranscriptPreview(transcript);
          setError("");
        } catch (e) {
          setError(e.message);
        } finally {
          setLoading(false);
          setIsRecording(false);
          stream.getTracks().forEach((track) => track.stop());
        }
      };

      recorder.start();
      setIsRecording(true);
      setError("");
    } catch (e) {
      setError(e.message || "Unable to access the microphone.");
    }
  }

  function handleSpeakQuestion() {
    if (!question?.text) return;
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setError("Text-to-speech is not supported in this browser.");
      return;
    }

    if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    const utterance = new SpeechSynthesisUtterance(question.text);
    utterance.lang = "en-US";
    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => {
      setIsSpeaking(false);
      setError("Could not play the question audio.");
    };

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }

  function applyTranscript() {
    if (!transcriptPreview.trim()) return;
    setAnswer((prev) => (prev ? `${prev.trim()} ${transcriptPreview.trim()}` : transcriptPreview.trim()));
    setTranscriptPreview("");
  }

  function clearAnswer() {
    setAnswer("");
    setTranscriptPreview("");
    setError("");
  }

  return (
    <div className="card">
      {error && <div className="error-box">{error}</div>}

      <div className="progress-label">Question {progress}</div>

      <div className="question-layout">
        <div className="question-main">
          <div className="q-meta">
            {question.topic && <span>{question.topic}</span>}
            <span>{question.difficulty}</span>
          </div>

          <div className="q-text">{question.text}</div>
          <div className="question-audio-row">
            <button
              type="button"
              className={`audio-button question-audio-button ${isSpeaking ? "recording" : ""}`}
              onClick={handleSpeakQuestion}
              disabled={loading}
              aria-label={isSpeaking ? "Stop question audio" : "Play question audio"}
              title={isSpeaking ? "Stop playing question" : "Play question aloud"}
            >
              {isSpeaking ? "■" : "🔊"}
            </button>
            <span className="audio-inline-label">Play question</span>
          </div>
        </div>

      </div>

      {transcriptPreview && (
        <div className="transcript-box">
          <div className="transcript-label">Voice transcript</div>
          <div className="transcript-text">{transcriptPreview}</div>
          <div className="transcript-actions">
            <button type="button" className="secondary-button" onClick={applyTranscript}>
              Use transcript
            </button>
            <button type="button" className="secondary-button ghost" onClick={() => setTranscriptPreview("")}>
              Dismiss
            </button>
          </div>
        </div>
      )}

      <label>Your answer</label>

      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        placeholder="Type your answer here, or use the mic button to speak..."
      />

      <div className="answer-actions">
        <button
          type="button"
          className={`mini-mic-button ${isRecording ? "recording" : ""}`}
          onClick={handleVoiceCapture}
          disabled={loading}
          aria-label={isRecording ? "Stop recording answer" : "Record answer"}
          title={isRecording ? "Stop recording" : "Record answer"}
        >
          {isRecording ? "■" : "🎙️"}
        </button>
        <span className="audio-inline-label answer-inline-label">
          {isRecording ? `Recording ${new Date(recordingSeconds * 1000).toISOString().slice(14, 19)}` : loading ? "Transcribing…" : "Record answer"}
        </span>
        <button onClick={handleSubmit} disabled={loading}>
          {loading ? "Submitting..." : "Submit Answer"}
        </button>
        {answer && (
          <button type="button" className="secondary-button ghost" onClick={clearAnswer}>
            Clear answer
          </button>
        )}
      </div>
    </div>
  );
}
