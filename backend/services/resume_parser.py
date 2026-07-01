import os
import io
import logging
import pdfplumber
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from each page of a PDF."""
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
    if not text_parts:
        raise ValueError("Could not extract any text from the PDF. The file may be scanned/image-based.")
    return "\n".join(text_parts)


def structure_resume(raw_text: str) -> dict:
    """Use LLM to parse raw resume text into structured JSON."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        logger.warning("GROQ_API_KEY not set — returning empty structure.")
        return {"skills": [], "experience": [], "education": [], "contact": {}}

    llm = ChatGroq(
        temperature=0,
        groq_api_key=api_key,
        model_name=DEFAULT_MODEL,
    )
    prompt = PromptTemplate.from_template(
        """
        ### RESUME TEXT:
        {resume_text}

        ### INSTRUCTION:
        Parse this resume and return a JSON object with these exact keys:
        - skills: list of technical and soft skills
        - experience: list of objects with keys: company, role, duration, description
        - education: list of objects with keys: institution, degree, year
        - contact: object with keys: name, email, phone (extract if present)

        Only return valid JSON. No preamble.
        ### VALID JSON (NO PREAMBLE):
        """
    )
    chain = prompt | llm | JsonOutputParser()
    try:
        return chain.invoke({"resume_text": raw_text[:8000]})
    except Exception as e:
        logger.error(f"Resume structuring failed: {e}")
        return {"skills": [], "experience": [], "education": [], "contact": {}}
