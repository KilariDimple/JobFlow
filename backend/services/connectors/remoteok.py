import logging
from datetime import datetime, timezone
import httpx

logger = logging.getLogger(__name__)

REMOTEOK_API = "https://remoteok.com/api"


def _parse_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return None


def fetch_jobs() -> list[dict]:
    jobs = []
    try:
        with httpx.Client(timeout=20, headers={"User-Agent": "jobsearch-app/1.0"}) as client:
            resp = client.get(REMOTEOK_API)
            resp.raise_for_status()
            data = resp.json()
            # First element is metadata, skip it
            for job in data[1:]:
                if not isinstance(job, dict):
                    continue
                jobs.append({
                    "source_platform": "RemoteOK",
                    "title": job.get("position", ""),
                    "company": job.get("company", ""),
                    "location": job.get("location") or "Remote",
                    "description": job.get("description") or "",
                    "posted_at": _parse_date(job.get("date")),
                    "apply_url": job.get("url") or f"https://remoteok.com/remote-jobs/{job.get('slug', '')}",
                    "remote": True,
                })
    except Exception as e:
        logger.warning(f"RemoteOK fetch failed: {e}")
    return jobs
