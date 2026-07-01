import logging
from datetime import datetime, timezone
import httpx

logger = logging.getLogger(__name__)

REMOTIVE_API = "https://remotive.com/api/remote-jobs"


def _parse_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return None


def fetch_jobs(limit: int = 100) -> list[dict]:
    jobs = []
    try:
        with httpx.Client(timeout=20) as client:
            resp = client.get(REMOTIVE_API, params={"limit": limit})
            resp.raise_for_status()
            for job in resp.json().get("jobs", []):
                jobs.append({
                    "source_platform": "Remotive",
                    "title": job.get("title", ""),
                    "company": job.get("company_name", ""),
                    "location": job.get("candidate_required_location") or "Remote",
                    "description": job.get("description") or "",
                    "posted_at": _parse_date(job.get("publication_date")),
                    "apply_url": job.get("url", ""),
                    "remote": True,
                })
    except Exception as e:
        logger.warning(f"Remotive fetch failed: {e}")
    return jobs
