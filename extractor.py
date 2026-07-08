"""
extractor.py
------------
Job: send raw resume text to Claude and get back clean, structured data
(skills, years of experience, education, red flags).

This is where the "AI" actually does understanding work — turning messy
human-written text into a predictable JSON shape our code can rely on.
"""

import json
from .llm_client import call_llm

SYSTEM_PROMPT = """You are a resume-parsing assistant. You will be given the raw \
text of one resume. Extract structured information from it.

Rules:
- Only extract what is actually stated in the text. Never invent or assume details.
- If a field is not present, use an empty list, empty string, or null as appropriate.
- "experience_years" should be your best numeric estimate of total professional \
experience based on listed roles and dates. If it cannot be determined, use null.
- "red_flags" should note only observable patterns (e.g. "6-month unexplained gap \
between Role A and Role B in 2022", "no dates listed for any role"). Never guess \
at reasons behind a pattern (e.g. do not say why a gap exists).
- Do NOT extract or infer: name, gender, age, ethnicity, marital status, or \
graduation year used as an age proxy. This tool intentionally ignores those \
fields to reduce bias in screening.

Respond with ONLY valid JSON, no preamble, no markdown fences. Shape:
{
  "skills": ["skill1", "skill2"],
  "experience_years": 3.5,
  "education": "highest degree + field, as stated",
  "roles": ["Job Title @ Company (dates if stated)"],
  "red_flags": ["observed pattern, no speculation"]
}
"""


def extract_fields(resume_text: str, client=None) -> dict:
    """
    Sends resume text to the configured LLM (Claude or Groq) and returns a
    structured dict. Truncates very long resumes to keep cost/latency predictable.
    `client` is whatever get_llm_client() returned -- pass it in from the
    pipeline so we don't reconnect on every single resume.
    """
    # Guard against absurdly long files (e.g. a resume with an embedded image dump)
    text = resume_text[:12000]

    raw = call_llm(client, system=SYSTEM_PROMPT, user_content=text, max_tokens=1000)
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # If Claude ever returns malformed JSON, fail loudly with the raw output
        # visible, rather than silently corrupting downstream scoring.
        return {
            "skills": [],
            "experience_years": None,
            "education": "",
            "roles": [],
            "red_flags": [f"PARSE_ERROR: could not parse model output: {raw[:200]}"],
        }
