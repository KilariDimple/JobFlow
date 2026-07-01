from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Application, JobListing
from backend.models.application import APPLICATION_STATUSES

router = APIRouter(prefix="/applications", tags=["applications"])


class ApplicationIn(BaseModel):
    job_id: int
    status: str = "Saved"
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class ApplicationOut(BaseModel):
    id: int
    job_id: int
    status: str
    applied_at: datetime
    notes: Optional[str] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    apply_url: Optional[str] = None

    model_config = {"from_attributes": True}


@router.post("", response_model=ApplicationOut)
def create_application(data: ApplicationIn, db: Session = Depends(get_db)):
    if data.status not in APPLICATION_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {APPLICATION_STATUSES}")

    job = db.query(JobListing).filter(JobListing.id == data.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    existing = db.query(Application).filter(Application.job_id == data.job_id).first()
    if existing:
        existing.status = data.status
        if data.notes is not None:
            existing.notes = data.notes
        db.commit()
        db.refresh(existing)
        app = existing
    else:
        app = Application(job_id=data.job_id, status=data.status, notes=data.notes or "")
        db.add(app)
        db.commit()
        db.refresh(app)

    return _enrich(app, job)


@router.get("")
def list_applications(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Application)
    if status:
        q = q.filter(Application.status == status)
    apps = q.order_by(Application.applied_at.desc()).all()
    return [_enrich(a, a.job) for a in apps]


@router.patch("/{app_id}", response_model=ApplicationOut)
def update_application(app_id: int, data: ApplicationUpdate, db: Session = Depends(get_db)):
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    if data.status:
        if data.status not in APPLICATION_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {APPLICATION_STATUSES}")
        app.status = data.status
    if data.notes is not None:
        app.notes = data.notes
    db.commit()
    db.refresh(app)
    return _enrich(app, app.job)


def _enrich(app: Application, job: JobListing) -> dict:
    return {
        "id": app.id,
        "job_id": app.job_id,
        "status": app.status,
        "applied_at": app.applied_at,
        "notes": app.notes,
        "job_title": job.title if job else None,
        "company": job.company if job else None,
        "apply_url": job.apply_url if job else None,
    }
