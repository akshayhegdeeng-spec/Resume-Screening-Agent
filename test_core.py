"""
test_core.py
------------
Lightweight tests for the parts of this agent that don't require an API call
(parsing and scoring). Run with: python test_core.py

This does NOT test extractor.py or the reasoning half of scorer.py, since
those require a live ANTHROPIC_API_KEY and network access -- they're covered
by actually running main.py end to end instead.
"""

from pathlib import Path

from core.parser import parse_resume, load_resumes_from_folder
from core.scorer import compute_similarity_score, confidence_label

PASS = "PASS"
FAIL = "FAIL"


def check(label, condition):
    print(f"[{PASS if condition else FAIL}] {label}")
    return condition


def main():
    all_ok = True

    # --- Parsing ---
    resumes = load_resumes_from_folder("data/resumes")
    all_ok &= check("Loads all 10 sample resumes", len(resumes) == 10)
    all_ok &= check(
        "Handles at least 2 file formats",
        len({Path(f).suffix for f in resumes}) >= 2,
    )
    all_ok &= check(
        "Parsed text is non-empty for every resume",
        all(len(t.strip()) > 0 for t in resumes.values()),
    )

    # --- Scoring ---
    jd_text = Path("data/job_description.txt").read_text()
    scores = {f: compute_similarity_score(t, jd_text) for f, t in resumes.items()}

    all_ok &= check(
        "Backend-matching resume scores higher than the graphic designer",
        scores["candidate_01_alex_strong.txt"] > scores["candidate_04_priya_weak.txt"],
    )
    all_ok &= check(
        "All scores are within 0-100 range",
        all(0 <= s <= 100 for s in scores.values()),
    )
    all_ok &= check(
        "Score is deterministic (same input -> same output)",
        compute_similarity_score(jd_text, jd_text) == compute_similarity_score(jd_text, jd_text),
    )

    # --- Confidence labels ---
    all_ok &= check(
        "Thin extraction data forces Low confidence regardless of score",
        confidence_label(90, {"skills": []}) == "Low (sparse extracted data — verify manually)",
    )
    all_ok &= check(
        "High score + real skills gives High confidence",
        confidence_label(75, {"skills": ["Python"]}) == "High",
    )

    print("\n" + ("All checks passed." if all_ok else "Some checks FAILED — see above."))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
