import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.services.email_chain import Chain
from backend.services.portfolio import Portfolio
from backend.services.utils import clean_text

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/generate-email", tags=["email"])
_chain: Chain | None = None
_portfolio: Portfolio | None = None


def get_chain() -> Chain:
    global _chain
    if _chain is None:
        _chain = Chain()
    return _chain


def get_portfolio() -> Portfolio:
    global _portfolio
    if _portfolio is None:
        _portfolio = Portfolio()
        _portfolio.load_portfolio()
    return _portfolio


class EmailRequest(BaseModel):
    url: str
    sender_name: str = "Your Name"
    sender_pitch: str = "I am a software professional with expertise in building scalable solutions."


class EmailResponse(BaseModel):
    emails: list[str]
    jobs_found: int


def _load_webpage(url: str) -> str:
    """Load webpage content. Try langchain WebBaseLoader first, fall back to httpx."""
    try:
        from langchain_community.document_loaders import WebBaseLoader
        loader = WebBaseLoader([url])
        docs = loader.load()
        if docs:
            return docs[0].page_content
    except ImportError:
        logger.warning("langchain_community WebBaseLoader not available, falling back to httpx.")
    except Exception as e:
        logger.warning(f"WebBaseLoader failed: {e}, falling back to httpx.")

    # Fallback: use httpx directly
    import httpx
    try:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "Mozilla/5.0 JobFlow/1.0"})
            resp.raise_for_status()
            return resp.text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not load URL: {e}")


@router.post("", response_model=EmailResponse)
def generate_email(req: EmailRequest):
    """Scrape a job posting URL, extract jobs via LLM, and generate personalized cold emails."""
    try:
        chain = get_chain()
        portfolio = get_portfolio()
        raw = _load_webpage(req.url)
        cleaned = clean_text(raw)
        if not cleaned or len(cleaned) < 50:
            raise HTTPException(status_code=400, detail="Could not extract meaningful content from the URL.")
        jobs = chain.extract_jobs(cleaned)
        emails = []
        for job in jobs:
            skills = job.get("skills", [])
            links = portfolio.query_links(skills)
            email = chain.write_mail(job, links, req.sender_name, req.sender_pitch)
            emails.append(email)
        return EmailResponse(emails=emails, jobs_found=len(jobs))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
