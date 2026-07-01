import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import cast, Text, nulls_last
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database import get_db
from backend.models import JobListing
from backend.schemas.job_listing import JobListingOut, JobsResponse
from backend.services.utils import classify_experience_level, classify_field_tags
from backend.services.connectors import greenhouse, lever, adzuna, remotive, remoteok, unstop

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])

RECENCY_MAP = {
    "24h": timedelta(hours=24),
    "48h": timedelta(hours=48),
    "3d": timedelta(days=3),
    "7d": timedelta(days=7),
}


def _upsert_jobs(db: Session, raw_jobs: list[dict]):
    """Insert new jobs, skip duplicates by apply_url."""
    inserted = 0
    for job in raw_jobs:
        if not job.get("apply_url") or not job.get("title"):
            continue
        exists = db.query(JobListing).filter(JobListing.apply_url == job["apply_url"]).first()
        if exists:
            continue
        title = job.get("title", "")
        desc = job.get("description", "")
        job["experience_level"] = classify_experience_level(title, desc)
        job["field_tags"] = classify_field_tags(title, desc)
        db.add(JobListing(**job))
        inserted += 1
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.warning("IntegrityError during job upsert — rolled back.")
    return inserted


@router.post("/refresh")
def refresh_jobs(db: Session = Depends(get_db)):
    """Fetch jobs from all connectors and upsert into database."""
    results = {"sources": {}, "total_inserted": 0}

    sources = [
        ("Greenhouse", lambda: greenhouse.fetch_jobs(greenhouse.get_companies())),
        ("Lever", lambda: lever.fetch_jobs(lever.get_companies())),
        ("Adzuna", lambda: adzuna.fetch_jobs()),
        ("Remotive", lambda: remotive.fetch_jobs()),
        ("RemoteOK", lambda: remoteok.fetch_jobs()),
        ("Unstop", lambda: unstop.fetch_jobs()),
    ]

    for name, fetcher in sources:
        try:
            jobs = fetcher()
            count = _upsert_jobs(db, jobs)
            results["sources"][name] = {"fetched": len(jobs), "inserted": count}
            results["total_inserted"] += count
            logger.info(f"{name}: fetched={len(jobs)}, inserted={count}")
        except Exception as e:
            results["sources"][name] = {"error": str(e)}
            logger.error(f"{name} connector failed: {e}")

    return results


@router.get("", response_model=JobsResponse)
def list_jobs(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    search: Optional[str] = Query(None),
    posted_within: Optional[str] = Query(None, description="24h|48h|3d|7d"),
    experience_level: Optional[str] = Query(None),
    field_tag: Optional[str] = Query(None),
    remote: Optional[bool] = Query(None),
    source_platform: Optional[str] = Query(None),
):
    """Paginated, filterable job listing."""
    q = db.query(JobListing)

    if search:
        like = f"%{search}%"
        q = q.filter(
            JobListing.title.ilike(like) |
            JobListing.company.ilike(like) |
            JobListing.description.ilike(like)
        )

    if posted_within and posted_within in RECENCY_MAP:
        cutoff = datetime.now(timezone.utc) - RECENCY_MAP[posted_within]
        q = q.filter(JobListing.posted_at >= cutoff)

    if experience_level:
        q = q.filter(JobListing.experience_level == experience_level)

    if field_tag:
        q = q.filter(cast(JobListing.field_tags, Text).like(f'%"{field_tag}"%'))

    if remote is not None:
        q = q.filter(JobListing.remote == remote)

    if source_platform:
        q = q.filter(JobListing.source_platform == source_platform)

    total = q.count()
    jobs = q.order_by(nulls_last(JobListing.posted_at.desc())).offset((page - 1) * limit).limit(limit).all()

    return JobsResponse(total=total, page=page, limit=limit, jobs=jobs)
