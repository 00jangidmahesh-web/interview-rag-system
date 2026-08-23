import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import SUPPORTED_ROLES, settings
from app.database import get_db
from app.models import Candidate, InterviewSession, Question, Answer
from app.schemas import (
    AudioTranscriptionResponse,
    StartInterviewRequest,
    StartInterviewResponse,
    QuestionOut,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    SessionStateResponse,
)
from app.services import question_generator

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/transcribe-audio", response_model=AudioTranscriptionResponse)
async def transcribe_audio(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not settings.openai_api_key:
        raise HTTPException(400, "OPENAI_API_KEY is not configured.")

    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(400, "Uploaded audio is empty.")

    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        buffer = io.BytesIO(audio_bytes)
        buffer.name = file.filename or "recording.webm"

        response = client.audio.transcriptions.create(
            model=getattr(settings, "whisper_model", "whisper-1"),
            file=buffer,
        )
        transcript = (response.text or "").strip()
        if not transcript:
            raise HTTPException(422, "OpenAI did not return any transcript.")
        return AudioTranscriptionResponse(transcript=transcript, status="ok")
    except Exception as exc:
        raise HTTPException(500, f"Could not transcribe audio: {exc}")


def _to_question_out(q: Question) -> QuestionOut:
    return QuestionOut(
        question_id=q.id,
        order_index=q.order_index,
        text=q.text,
        topic=q.topic,
        difficulty=q.difficulty,
    )


@router.post("/start", response_model=StartInterviewResponse)
def start_interview(payload: StartInterviewRequest, db: Session = Depends(get_db)):
    if payload.role not in SUPPORTED_ROLES:
        raise HTTPException(400, f"Unsupported role. Choose one of {SUPPORTED_ROLES}")

    candidate = db.query(Candidate).filter(Candidate.id == payload.candidate_id).first()
    if not candidate:
        raise HTTPException(404, "Candidate not found. Upload a resume first.")

    session = InterviewSession(candidate_id=candidate.id, role=payload.role)
    db.add(session)
    db.flush()  # get session.id without full commit

    generated = question_generator.generate_questions_for_session(
        role=payload.role, skills=candidate.extracted_skills
    )
    if not generated:
        raise HTTPException(500, "Failed to generate any interview questions.")

    for i, q in enumerate(generated):
        db.add(
            Question(
                session_id=session.id,
                order_index=i,
                text=q["text"],
                topic=q["topic"],
                difficulty=q["difficulty"],
                source_chunk_ids=q["source_chunk_ids"],
                source_chunk_preview=q["source_chunk_preview"],
            )
        )
    db.commit()
    db.refresh(session)

    first_question = session.questions[0]
    return StartInterviewResponse(
        session_id=session.id,
        role=session.role,
        total_questions=len(session.questions),
        question=_to_question_out(first_question),
    )


@router.post("/answer", response_model=SubmitAnswerResponse)
def submit_answer(payload: SubmitAnswerRequest, db: Session = Depends(get_db)):
    session = db.query(InterviewSession).filter(InterviewSession.id == payload.session_id).first()
    if not session:
        raise HTTPException(404, "Session not found.")

    question = db.query(Question).filter(Question.id == payload.question_id).first()
    if not question or question.session_id != session.id:
        raise HTTPException(404, "Question not found in this session.")
    if question.answer:
        raise HTTPException(400, "This question has already been answered.")

    db.add(Answer(question_id=question.id, answer_text=payload.answer_text))
    db.commit()

    answered_count = sum(1 for q in session.questions if q.answer)
    total = len(session.questions)

    next_q = next((q for q in session.questions if not q.answer), None)
    if next_q is None:
        session.status = "completed"
        import datetime

        session.completed_at = datetime.datetime.utcnow()
        db.commit()
        return SubmitAnswerResponse(status="completed", next_question=None, progress=f"{answered_count}/{total}")

    return SubmitAnswerResponse(
        status="next_question",
        next_question=_to_question_out(next_q),
        progress=f"{answered_count}/{total}",
    )


@router.get("/session/{session_id}", response_model=SessionStateResponse)
def get_session(session_id: str, db: Session = Depends(get_db)):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(404, "Session not found.")

    answered = sum(1 for q in session.questions if q.answer)
    total = len(session.questions)
    current = next((q for q in session.questions if not q.answer), None)

    return SessionStateResponse(
        session_id=session.id,
        role=session.role,
        status=session.status,
        current_question=_to_question_out(current) if current else None,
        progress=f"{answered}/{total}",
    )
