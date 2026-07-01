import logging
from datetime import datetime
import httpx

logger = logging.getLogger(__name__)

UNSTOP_API = "https://unstop.com/api/public/opportunity/search-result"


def _parse_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return None


def fetch_jobs() -> list[dict]:
    """Best-effort Unstop connector. Unofficial API — may break without notice."""
    jobs = []
    try:
        with httpx.Client(timeout=15, headers={"User-Agent": "jobsearch-app/1.0"}) as client:
            params = {"opportunity": "jobs", "per_page": 50, "page": 1}
            resp = client.get(UNSTOP_API, params=params)
            resp.raise_for_status()
            data = resp.json()
            items = data.get("data", {}).get("data", []) if isinstance(data, dict) else []
            for item in items:
                title = item.get("title") or item.get("opportunity_title") or ""
                company = (item.get("organisation") or {}).get("name") or ""
                apply_url = f"https://unstop.com/{item.get('public_url') or item.get('slug', '')}"
                if not title:
                    continue
                jobs.append({
                    "source_platform": "Unstop",
                    "title": title,
                    "company": company,
                    "location": item.get("city") or "India",
                    "description": item.get("description") or "",
                    "posted_at": _parse_date(item.get("start_date")),
                    "apply_url": apply_url,
                    "remote": False,
                })
    except Exception as e:
        logger.warning(f"Unstop fetch failed (non-critical): {e}")
    return jobs
