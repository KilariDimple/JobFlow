import os
import logging
from datetime import datetime, timezone
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

GREENHOUSE_API = "https://boards-api.greenhouse.io/v1/boards"


def _parse_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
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
                url = f"{GREENHOUSE_API}/{company}/jobs?content=true"
                resp = client.get(url)
                resp.raise_for_status()
                data = resp.json()
                for job in data.get("jobs", []):
                    jobs.append({
                        "source_platform": "Greenhouse",
                        "title": job.get("title", ""),
                        "company": company.title(),
                        "location": (job.get("location") or {}).get("name"),
                        "description": job.get("content") or "",
                        "posted_at": _parse_date(job.get("updated_at")),
                        "apply_url": job.get("absolute_url", ""),
                        "remote": "remote" in (job.get("title", "") + str(job.get("location", ""))).lower(),
                    })
            except Exception as e:
                logger.warning(f"Greenhouse fetch failed for {company}: {e}")
    return jobs


def get_companies() -> list[str]:
    raw = os.getenv("GREENHOUSE_COMPANIES", "")
    return [c.strip() for c in raw.split(",") if c.strip()]
