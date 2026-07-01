import os
import logging
from datetime import datetime, timezone
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

ADZUNA_API = "https://api.adzuna.com/v1/api/jobs"


def _parse_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return None


def fetch_jobs(country: str = "in", what: str = "software developer", results: int = 50) -> list[dict]:
    app_id = os.getenv("ADZUNA_APP_ID")
    api_key = os.getenv("ADZUNA_API_KEY")
    if not app_id or not api_key:
        logger.info("Adzuna credentials not set — skipping.")
        return []

    jobs = []
    try:
        with httpx.Client(timeout=20) as client:
            params = {
                "app_id": app_id,
                "app_key": api_key,
                "results_per_page": results,
                "what": what,
                "content-type": "application/json",
            }
            resp = client.get(f"{ADZUNA_API}/{country}/search/1", params=params)
            resp.raise_for_status()
            for job in resp.json().get("results", []):
                jobs.append({
                    "source_platform": "Adzuna",
                    "title": job.get("title", ""),
                    "company": (job.get("company") or {}).get("display_name", ""),
                    "location": (job.get("location") or {}).get("display_name"),
                    "description": job.get("description") or "",
                    "posted_at": _parse_date(job.get("created")),
                    "apply_url": job.get("redirect_url", ""),
                    "remote": "remote" in (job.get("title", "") + job.get("description", "")).lower(),
                })
    except Exception as e:
        logger.warning(f"Adzuna fetch failed: {e}")
    return jobs
