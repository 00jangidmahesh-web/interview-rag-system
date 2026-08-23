import datetime
import json
import uuid

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime.datetime:
    return datetime.datetime.utcnow()


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=True)
    resume_text = Column(Text, nullable=False)
    extracted_skills_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime, default=_now)

    sessions = relationship("InterviewSession", back_populates="candidate")

    @property
    def extracted_skills(self):
        return json.loads(self.extracted_skills_json)

    @extracted_skills.setter
    def extracted_skills(self, value):
        self.extracted_skills_json = json.dumps(value)


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True, default=_uuid)
    candidate_id = Column(String, ForeignKey("candidates.id"), nullable=False)
    role = Column(String, nullable=False)
    status = Column(String, default="in_progress")  # in_progress | completed
    created_at = Column(DateTime, default=_now)
    completed_at = Column(DateTime, nullable=True)

    candidate = relationship("Candidate", back_populates="sessions")
    questions = relationship(
        "Question", back_populates="session", order_by="Question.order_index"
    )


class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=_uuid)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    order_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    topic = Column(String, nullable=True)
    difficulty = Column(String, default="medium")  # easy | medium | hard
    source_chunk_ids_json = Column(Text, default="[]")  # traceability (7.5 in brief)
    source_chunk_preview = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)

    session = relationship("InterviewSession", back_populates="questions")
    answer = relationship("Answer", back_populates="question", uselist=False)

    @property
    def source_chunk_ids(self):
        return json.loads(self.source_chunk_ids_json)

    @source_chunk_ids.setter
    def source_chunk_ids(self, value):
        self.source_chunk_ids_json = json.dumps(value)


class Answer(Base):
    __tablename__ = "answers"

    id = Column(String, primary_key=True, default=_uuid)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False, unique=True)
    answer_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_now)

    question = relationship("Question", back_populates="answer")
