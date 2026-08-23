from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InterviewSession
from app.schemas import ResultsResponse, QAItem
from app.services.analysis import build_summary

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("/{session_id}", response_model=ResultsResponse)
def get_results(session_id: str, db: Session = Depends(get_db)):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(404, "Session not found.")

    qa_history = [
        QAItem(
            order_index=q.order_index,
            topic=q.topic,
            question=q.text,
            answer=q.answer.answer_text if q.answer else "(not answered)",
            source_chunk_preview=q.source_chunk_preview,
        )
        for q in session.questions
    ]

    summary = build_summary(session.questions)

    return ResultsResponse(
        session_id=session.id,
        role=session.role,
        candidate_skills=session.candidate.extracted_skills,
        qa_history=qa_history,
        topic_coverage=summary["topic_coverage"],
        insights=summary["insights"],
    )
