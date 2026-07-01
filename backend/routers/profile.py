import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Profile
from backend.services.github_fetcher import upsert_github_projects

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/profile", tags=["profile"])


class ProfileIn(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    work_auth_status: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    pitch: Optional[str] = None
    education_history: Optional[list] = None
    work_history: Optional[list] = None
    resume_id: Optional[int] = None


class LinksIn(BaseModel):
    github_username: Optional[str] = None
    linkedin_url: Optional[str] = None


def _get_or_create_profile(db: Session) -> Profile:
    """Get the singleton profile or create an empty one."""
    profile = db.query(Profile).first()
    if not profile:
        profile = Profile()
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("")
def get_profile(db: Session = Depends(get_db)):
    """Return the user profile (creates empty one if none exists)."""
    return _get_or_create_profile(db)


@router.put("")
def update_profile(data: ProfileIn, db: Session = Depends(get_db)):
    """Update profile fields (partial update — only non-null fields applied)."""
    profile = _get_or_create_profile(db)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/links")
def save_links(data: LinksIn, db: Session = Depends(get_db)):
    """Save GitHub/LinkedIn links and trigger GitHub project sync."""
    profile = _get_or_create_profile(db)
    if data.linkedin_url:
        profile.linkedin_url = data.linkedin_url
    if data.github_username:
        profile.github_url = f"https://github.com/{data.github_username}"

    projects = []
    if data.github_username:
        try:
            projects = upsert_github_projects(data.github_username, db)
            logger.info(f"Synced {len(projects)} GitHub projects for {data.github_username}")
        except Exception as e:
            logger.error(f"GitHub sync failed for {data.github_username}: {e}")

    db.commit()
    return {"message": "Links saved.", "github_projects_synced": len(projects)}
