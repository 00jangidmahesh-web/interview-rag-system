from typing import List, Optional

from pydantic import BaseModel


class UploadResumeResponse(BaseModel):
    candidate_id: str
    extracted_skills: List[str]
    resume_preview: str


class StartInterviewRequest(BaseModel):
    candidate_id: str
    role: str


class QuestionOut(BaseModel):
    question_id: str
    order_index: int
    text: str
    topic: Optional[str] = None
    difficulty: str


class StartInterviewResponse(BaseModel):
    session_id: str
    role: str
    total_questions: int
    question: QuestionOut


class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    answer_text: str


class SubmitAnswerResponse(BaseModel):
    status: str  # "next_question" | "completed"
    next_question: Optional[QuestionOut] = None
    progress: str  # e.g. "3/5"


class AudioTranscriptionResponse(BaseModel):
    transcript: str
    status: str = "ok"


class SessionStateResponse(BaseModel):
    session_id: str
    role: str
    status: str
    current_question: Optional[QuestionOut] = None
    progress: str


class QAItem(BaseModel):
    order_index: int
    topic: Optional[str]
    question: str
    answer: str
    source_chunk_preview: Optional[str] = None


class ResultsResponse(BaseModel):
    session_id: str
    role: str
    candidate_skills: List[str]
    qa_history: List[QAItem]
    topic_coverage: dict
    insights: dict
