from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.config import SUPPORTED_ROLES
from app.database import get_db
from app.models import Candidate
from app.schemas import UploadResumeResponse
from app.services import resume_parser

router = APIRouter(prefix="/api", tags=["candidates"])

ALLOWED_EXTENSIONS = (".pdf", ".txt")


@router.get("/roles")
def list_roles():
    return {"roles": SUPPORTED_ROLES}


@router.post("/candidates/upload-resume", response_model=UploadResumeResponse)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(400, "Only .pdf or .txt resumes are supported.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, "Uploaded file is empty.")

    text = resume_parser.extract_text(file.filename, file_bytes)
    if not text.strip():
        raise HTTPException(422, "Could not extract any text from the resume.")

    skills = resume_parser.extract_skills(text)
    name = resume_parser.extract_candidate_name(text)

    candidate = Candidate(name=name, resume_text=text)
    candidate.extracted_skills = skills
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    return UploadResumeResponse(
        candidate_id=candidate.id,
        extracted_skills=skills,
        resume_preview=text[:400],
    )
