import os
import logging
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


def _headers() -> dict:
    token = os.getenv("GITHUB_TOKEN")
    if token:
        return {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
    return {"Accept": "application/vnd.github.v3+json"}


def fetch_github_projects(username: str) -> list[dict]:
    """Fetch public repos for a GitHub user and return normalized project dicts."""
    projects = []
    try:
        with httpx.Client(timeout=15) as client:
            resp = client.get(f"{GITHUB_API}/users/{username}/repos?per_page=100&sort=updated", headers=_headers())
            resp.raise_for_status()
            repos = resp.json()

            for repo in repos:
                if repo.get("fork"):
                    continue
                lang_resp = client.get(f"{GITHUB_API}/repos/{username}/{repo['name']}/languages", headers=_headers())
                languages = list(lang_resp.json().keys()) if lang_resp.is_success else []

                projects.append({
                    "name": repo["name"],
                    "description": repo.get("description") or "",
                    "languages": languages,
                    "url": repo.get("html_url") or "",
                    "source": "github",
                    "techstack": ", ".join(languages),
                })
    except Exception as e:
        logger.error(f"GitHub fetch failed for {username}: {e}")
    return projects


def upsert_github_projects(username: str, db) -> list[dict]:
    from backend.models import Project
    fetched = fetch_github_projects(username)
    for proj_data in fetched:
        existing = db.query(Project).filter(Project.url == proj_data["url"]).first()
        if existing:
            existing.description = proj_data["description"]
            existing.languages = proj_data["languages"]
            existing.techstack = proj_data["techstack"]
        else:
            db.add(Project(**proj_data))
    db.commit()
    return fetched
