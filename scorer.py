"""
scorer.py
---------
Job: given a resume and a job description, produce:
  1. A numeric relevance score (0-100) using TF-IDF + cosine similarity
  2. A short plain-English reasoning from Claude explaining the fit

Why TF-IDF instead of just asking the LLM for a score?
An LLM asked "rate this 0-100" is inconsistent between runs and impossible to
audit -- you can't see WHY it gave a 73. TF-IDF cosine similarity is a real,
deterministic calculation: same inputs always produce the same score, and you
can inspect exactly which words drove the match. We use the LLM for what it's
good at (judgment, reasoning in plain English) and math for what math is good
at (a consistent, explainable number). See README for the full tradeoff note.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .llm_client import call_llm

REASONING_SYSTEM_PROMPT = """You are helping a recruiter understand a candidate-to-job \
match. You will be given a job description and one candidate's extracted profile \
(skills, experience, education, roles). Write a 2-3 sentence assessment.

Rules:
- Reference specific overlaps and specific gaps between the profile and the JD.
- Do not restate the numeric score, you are not given one.
- Do not comment on the candidate's name, age, gender, or any protected \
characteristic -- you were not given any of that information and should not need it.
- Be direct and specific, not generic ("strong candidate" tells a recruiter nothing;
  "has 4 of 5 required skills but no cloud/AWS experience listed" does).
"""


def compute_similarity_score(resume_text: str, jd_text: str) -> float:
    """
    Returns a 0-100 similarity score between a resume and a job description
    using TF-IDF vectorization + cosine similarity. Deterministic and free
    (no API call).
    """
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform([jd_text, resume_text])
    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    return round(float(similarity) * 100, 1)


def generate_reasoning(extracted_fields: dict, jd_text: str, client=None) -> str:
    """
    Asks the configured LLM (Claude or Groq) for a short, specific explanation
    of fit, based only on the ALREADY-EXTRACTED structured fields (not the raw
    resume) so the model can't accidentally reason about name/demographic info
    that might still be present in raw text.
    """
    profile_summary = (
        f"Skills: {extracted_fields.get('skills', [])}\n"
        f"Experience (years): {extracted_fields.get('experience_years')}\n"
        f"Education: {extracted_fields.get('education')}\n"
        f"Roles: {extracted_fields.get('roles', [])}\n"
    )

    user_message = f"JOB DESCRIPTION:\n{jd_text}\n\nCANDIDATE PROFILE:\n{profile_summary}"

    return call_llm(client, system=REASONING_SYSTEM_PROMPT, user_content=user_message, max_tokens=300)


def confidence_label(score: float, extracted_fields: dict) -> str:
    """
    A simple, transparent confidence label -- NOT another AI call.
    Low confidence when the score is borderline OR extraction was thin
    (e.g. no skills found at all, which usually means a parsing problem,
    not that the candidate has zero skills).
    """
    has_thin_data = len(extracted_fields.get("skills", [])) == 0

    if has_thin_data:
        return "Low (sparse extracted data — verify manually)"
    if score >= 60:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"
