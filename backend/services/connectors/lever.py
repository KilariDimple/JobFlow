import os
import logging
from datetime import datetime, timezone
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

LEVER_API = "https://api.lever.co/v0/postings"


def _parse_lever_date(ts: int | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
    except Exception:
        return None


def fetch_jobs(companies: list[str]) -> list[dict]:
    jobs = []
    with httpx.Client(timeout=20) as client:
        for company in companies:
            company = company.strip()
            if not company:
                continue
            try:
                resp = client.get(f"{LEVER_API}/{company}?mode=json")
                resp.raise_for_status()
                postings = resp.json()
                for job in postings:
                    categories = job.get("categories") or {}
                    location = categories.get("location") or categories.get("allLocations", [""])[0] if isinstance(categories.get("allLocations"), list) else None
                    jobs.append({
                        "source_platform": "Lever",
                        "title": job.get("text", ""),
                        "company": company.title(),
                        "location": location,
                        "description": job.get("descriptionPlain") or job.get("description") or "",
                        "posted_at": _parse_lever_date(job.get("createdAt")),
                        "apply_url": job.get("hostedUrl", ""),
                        "remote": "remote" in (job.get("text", "") + str(location or "")).lower(),
                    })
            except Exception as e:
                logger.warning(f"Lever fetch failed for {company}: {e}")
    return jobs


def get_companies() -> list[str]:
    raw = os.getenv("LEVER_COMPANIES", "")
    return [c.strip() for c in raw.split(",") if c.strip()]
