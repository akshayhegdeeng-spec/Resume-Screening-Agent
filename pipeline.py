"""
pipeline.py
-----------
Job: the Input -> Think -> Act -> Output loop for this whole agent.

    load JD
      |
    load resumes from folder
      |
    for each resume: parse -> extract fields (Claude) -> score (TF-IDF) -> reason (Claude)
      |
    rank all candidates by score, high to low
      |
    return structured results
"""

from .llm_client import get_llm_client
from .parser import load_resumes_from_folder
from .extractor import extract_fields
from .scorer import compute_similarity_score, generate_reasoning, confidence_label


def screen_resumes(jd_text: str, resumes_folder: str, progress_callback=None) -> list:
    """
    Runs the full screening pipeline over every resume in a folder.

    progress_callback: optional function(current_index, total, filename) so a
    UI (like the Streamlit app) can show live progress instead of a frozen screen.

    Returns a list of result dicts, sorted best-match first.
    """
    client = get_llm_client()  # one client, reused across all calls in this run

    resumes = load_resumes_from_folder(resumes_folder)
    total = len(resumes)
    results = []

    for i, (filename, resume_text) in enumerate(resumes.items(), start=1):
        if progress_callback:
            progress_callback(i, total, filename)

        fields = extract_fields(resume_text, client=client)
        score = compute_similarity_score(resume_text, jd_text)
        reasoning = generate_reasoning(fields, jd_text, client=client)
        confidence = confidence_label(score, fields)

        results.append({
            "filename": filename,
            "score": score,
            "confidence": confidence,
            "skills": fields.get("skills", []),
            "experience_years": fields.get("experience_years"),
            "education": fields.get("education", ""),
            "roles": fields.get("roles", []),
            "red_flags": fields.get("red_flags", []),
            "reasoning": reasoning,
        })

    results.sort(key=lambda r: r["score"], reverse=True)

    # Add rank after sorting so it reflects final order
    for rank, r in enumerate(results, start=1):
        r["rank"] = rank

    return results
