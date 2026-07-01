import os
import logging
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Use the free-tier available model. llama-3.3-70b-versatile is the best free option.
# Fallback: llama-3.1-8b-instant (smaller but always available)
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


class Chain:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.warning("GROQ_API_KEY not set — LLM features will fail.")
        self.llm = ChatGroq(
            temperature=0,
            groq_api_key=api_key,
            model_name=DEFAULT_MODEL,
        )

    def extract_jobs(self, cleaned_text: str) -> list[dict]:
        """Extract job postings from scraped page text using LLM."""
        prompt_extract = PromptTemplate.from_template(
            """
            ### SCRAPED TEXT FROM WEBSITE:
            {page_data}
            ### INSTRUCTION:
            The scraped text is from the career's page of a website.
            Your job is to extract the job postings and return them in JSON format containing the following keys:
            `role`, `experience`, `skills` and `description`.
            Only return the valid JSON.
            ### VALID JSON (NO PREAMBLE):
            """
        )
        chain_extract = prompt_extract | self.llm
        res = chain_extract.invoke(input={"page_data": cleaned_text[:6000]})
        try:
            json_parser = JsonOutputParser()
            res = json_parser.parse(res.content)
        except OutputParserException:
            raise OutputParserException("Context too big. Unable to parse jobs.")
        return res if isinstance(res, list) else [res]

    def write_mail(self, job: dict, links: list, sender_name: str, sender_pitch: str) -> str:
        """Generate a personalized cold email for a given job posting."""
        prompt_email = PromptTemplate.from_template(
            """
            ### JOB DESCRIPTION:
            {job_description}

            ### INSTRUCTION:
            You are {sender_name}. {sender_pitch}
            Your job is to write a cold email to the hiring manager regarding the job mentioned above,
            describing your capabilities in fulfilling their needs.
            Also add the most relevant ones from the following links to showcase your portfolio: {link_list}
            Write in first person. Do not provide a preamble.
            ### EMAIL (NO PREAMBLE):
            """
        )
        chain_email = prompt_email | self.llm
        res = chain_email.invoke({
            "job_description": str(job),
            "link_list": links,
            "sender_name": sender_name,
            "sender_pitch": sender_pitch,
        })
        return res.content
