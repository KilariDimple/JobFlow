import os
import re
import logging
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

STOPWORDS = {
    "the", "and", "for", "are", "with", "you", "that", "this", "have", "from",
    "will", "your", "they", "their", "has", "been", "would", "about", "what",
    "which", "when", "were", "not", "but", "all", "can", "more", "also", "use",
    "our", "work", "team", "role", "job", "position", "candidate", "experience",
    "skills", "ability", "strong", "excellent", "preferred", "required", "plus",
}


def _extract_keywords(text: str) -> set[str]:
    """Extract meaningful keywords from text, filtering stopwords."""
    words = re.findall(r"\b[a-zA-Z][a-zA-Z+#.]{2,}\b", text.lower())
    return {w for w in words if w not in STOPWORDS}


def rule_based_score(resume_text: str, jd_text: str) -> tuple[int, list[str], list[str]]:
    """Calculate keyword overlap score between resume and job description."""
    resume_kw = _extract_keywords(resume_text)
    jd_kw = _extract_keywords(jd_text)
    matched = sorted(resume_kw & jd_kw)
    missing = sorted(jd_kw - resume_kw)
    score = int((len(matched) / max(len(jd_kw), 1)) * 100)
    return min(score, 100), matched, missing


def llm_qualitative_review(resume_text: str, jd_text: str) -> dict:
    """Use LLM to provide a qualitative ATS review."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        logger.warning("GROQ_API_KEY not set — skipping LLM review.")
        return {"qualitative_score": 0, "missing_skills": [], "format_flags": [], "explanation": "LLM review unavailable (no API key)."}

    llm = ChatGroq(
        temperature=0,
        groq_api_key=api_key,
        model_name=DEFAULT_MODEL,
    )
    prompt = PromptTemplate.from_template(
        """
        ### JOB DESCRIPTION:
        {jd_text}

        ### RESUME:
        {resume_text}

        ### INSTRUCTION:
        Evaluate how well this resume matches the job description as an ATS system would.
        Return a JSON object with these keys:
        - qualitative_score: integer 0-100
        - missing_skills: list of important skills in JD not clearly shown in resume
        - format_flags: list of format issues (e.g. "no contact info", "uses tables", "no measurable achievements")
        - explanation: 2-3 sentence summary of fit

        Only return valid JSON. No preamble.
        ### VALID JSON (NO PREAMBLE):
        """
    )
    chain = prompt | llm | JsonOutputParser()
    try:
        return chain.invoke({
            "jd_text": jd_text[:4000],
            "resume_text": resume_text[:4000],
        })
    except Exception as e:
        logger.error(f"LLM ATS review failed: {e}")
        return {"qualitative_score": 0, "missing_skills": [], "format_flags": [], "explanation": "LLM review unavailable."}


def compute_ats_score(resume_text: str, jd_text: str) -> dict:
    """Compute combined ATS score (60% rule-based + 40% LLM qualitative)."""
    rule_score, matched, missing = rule_based_score(resume_text, jd_text)
    llm_result = llm_qualitative_review(resume_text, jd_text)
    llm_score = llm_result.get("qualitative_score", 0)

    # Ensure llm_score is an integer
    try:
        llm_score = int(llm_score)
    except (ValueError, TypeError):
        llm_score = 0

    final_score = int(rule_score * 0.6 + llm_score * 0.4)
    return {
        "score": min(final_score, 100),
        "matched_keywords": matched[:30],
        "missing_keywords": (missing + llm_result.get("missing_skills", []))[:20],
        "format_flags": llm_result.get("format_flags", []),
        "explanation": llm_result.get("explanation", ""),
    }
