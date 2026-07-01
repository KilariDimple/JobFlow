from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Resume
from backend.services.resume_parser import extract_text_from_pdf, structure_resume
from backend.services.ats_scorer import compute_ats_score

router = APIRouter(tags=["resume"])


class ATSRequest(BaseModel):
    resume_id: int
    job_description: str


class ATSResponse(BaseModel):
    score: int
    matched_keywords: list[str]
    missing_keywords: list[str]
    format_flags: list[str]
    explanation: str


@router.post("/profile/resume")
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    content = await file.read()
    try:
        raw_text = extract_text_from_pdf(content)
        parsed = structure_resume(raw_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Resume parsing failed: {e}")

    resume = Resume(filename=file.filename, raw_text=raw_text, parsed_json=parsed)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return {"id": resume.id, "filename": resume.filename, "parsed": parsed}


@router.get("/profile/resume/{resume_id}")
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"id": resume.id, "filename": resume.filename, "parsed": resume.parsed_json}


@router.post("/profile/resume/ats-score", response_model=ATSResponse)
def ats_score(req: ATSRequest, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == req.resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    result = compute_ats_score(resume.raw_text, req.job_description)
    return ATSResponse(**result)
