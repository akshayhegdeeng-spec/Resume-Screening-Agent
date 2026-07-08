"""
app.py
------
Streamlit UI for the Resume Screening Agent.

This is a thin presentation layer -- all real logic lives in core/.
Run with: streamlit run app.py
"""

import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from core.pipeline import screen_resumes

load_dotenv()

st.set_page_config(
    page_title="Case File — Resume Screening Agent",
    page_icon="📋",
    layout="wide",
)

# ---------------------------------------------------------------------------
# DESIGN SYSTEM
# Palette:
#   ink        #12161C  (background)
#   ink-raised #1B212B  (cards)
#   paper      #EDE7D9  (primary text, "paper" against the ink)
#   paper-dim  #9AA3B2  (secondary text)
#   signal     #E0A458  (amber highlighter accent — score/attention color)
#   good       #6FA787  (muted sage green — high match)
#   warn       #C97A5B  (muted clay — red flags / low match)
#   line       #2A3140  (hairline dividers)
# Type: Source Serif 4 (display/headers) + IBM Plex Mono (data/scores) + system sans (body)
# Signature element: folder-tab navigation + redacted-bar dividers + a left
# "case number" rail on each candidate card, like a real file folder.
# ---------------------------------------------------------------------------

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600;700&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500&display=swap');

:root {
    --ink: #12161C;
    --ink-raised: #1B212B;
    --paper: #EDE7D9;
    --paper-dim: #9AA3B2;
    --signal: #E0A458;
    --good: #6FA787;
    --warn: #C97A5B;
    --line: #2A3140;
}

.stApp {
    background: var(--ink);
    color: var(--paper);
    font-family: 'Inter', sans-serif;
}

/* Push content below Streamlit's own toolbar (Deploy button / menu bar),
   which sits fixed at the top and otherwise overlaps our masthead */
.block-container {
    padding-top: 5rem;
    max-width: 1100px;
}

/* Make Streamlit's built-in header bar transparent so it blends into our
   dark background instead of showing as a jarring white/grey strip */
[data-testid="stHeader"] {
    background: transparent;
}

/* ---- Header / masthead ---- */
.case-masthead {
    border-bottom: 1px solid var(--line);
    padding-bottom: 1.25rem;
    margin-bottom: 1.75rem;
}
.case-eyebrow {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--signal);
    margin-bottom: 0.4rem;
}
.case-title {
    font-family: 'Source Serif 4', serif;
    font-weight: 700;
    font-size: 2.1rem;
    color: var(--paper);
    margin: 0;
}
.case-subtitle {
    color: var(--paper-dim);
    font-size: 0.95rem;
    margin-top: 0.35rem;
}

/* ---- Section labels ---- */
.section-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--paper-dim);
    border-left: 2px solid var(--signal);
    padding-left: 0.6rem;
    margin: 1.6rem 0 0.75rem 0;
}

/* ---- Candidate card ("case file") ---- */
.candidate-card {
    background: var(--ink-raised);
    border: 1px solid var(--line);
    border-left: 3px solid var(--signal);
    border-radius: 4px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 0.85rem;
}
.candidate-card.rank-1 { border-left-color: var(--good); }

.candidate-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 1rem;
}
.candidate-name {
    font-family: 'Source Serif 4', serif;
    font-weight: 600;
    font-size: 1.05rem;
    color: var(--paper);
}
.candidate-rank {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    color: var(--paper-dim);
}
.candidate-score {
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 600;
    font-size: 1.3rem;
    color: var(--signal);
}
.candidate-confidence {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    color: var(--paper-dim);
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.candidate-reasoning {
    color: var(--paper-dim);
    font-size: 0.9rem;
    line-height: 1.5;
    margin-top: 0.6rem;
}
.skill-chip {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    background: rgba(224, 164, 88, 0.1);
    color: var(--signal);
    border: 1px solid rgba(224, 164, 88, 0.35);
    border-radius: 3px;
    padding: 0.15rem 0.5rem;
    margin: 0.15rem 0.3rem 0.15rem 0;
}
.red-flag {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    color: var(--warn);
    margin-top: 0.5rem;
}

/* ---- Streamlit widget overrides ---- */
[data-testid="stFileUploader"], .stTextArea textarea {
    background: var(--ink-raised) !important;
    border: 1px solid var(--line) !important;
    color: var(--paper) !important;
}
.stButton button {
    background: var(--signal) !important;
    color: var(--ink) !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 600 !important;
    border: none !important;
    border-radius: 3px !important;
    letter-spacing: 0.04em;
}
.stButton button:hover {
    background: #EBB679 !important;
}
[data-testid="stSidebar"] {
    background: var(--ink-raised);
    border-right: 1px solid var(--line);
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------
st.markdown("""
<div class="case-masthead">
    <div class="case-eyebrow">Resume Screening Agent · Case Intake</div>
    <h1 class="case-title">Candidate Shortlist Builder</h1>
    <div class="case-subtitle">Upload a job description and a batch of resumes.
    Every candidate is scored with a transparent similarity metric and reviewed
    for fit — no black-box numbers.</div>
</div>
""", unsafe_allow_html=True)

_provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()
_required_key = "GROQ_API_KEY" if _provider == "groq" else "ANTHROPIC_API_KEY"
if not os.environ.get(_required_key):
    st.warning(
        f"No `{_required_key}` found (LLM_PROVIDER is set to `{_provider}`). "
        "Copy `.env.example` to `.env` and add your key before running a screening pass.",
        icon="⚠️",
    )

# ---------------------------------------------------------------------------
# INPUTS
# ---------------------------------------------------------------------------
st.markdown('<div class="section-label">01 — Job Description</div>', unsafe_allow_html=True)
jd_text = st.text_area(
    "Paste the job description",
    height=160,
    placeholder="Paste the job description here, or load the sample below...",
    label_visibility="collapsed",
)

col_a, col_b = st.columns([1, 3])
with col_a:
    if st.button("Load sample JD"):
        st.session_state["jd_override"] = Path("data/job_description.txt").read_text()
if "jd_override" in st.session_state:
    jd_text = st.session_state["jd_override"]
    st.info("Sample job description loaded below.", icon="📄")
    st.text(jd_text[:300] + "...")

st.markdown('<div class="section-label">02 — Resumes</div>', unsafe_allow_html=True)
uploaded_files = st.file_uploader(
    "Upload resumes (PDF, DOCX, or TXT)",
    type=["pdf", "docx", "txt"],
    accept_multiple_files=True,
    label_visibility="collapsed",
)
use_sample_resumes = st.checkbox("Use the 10 sample resumes instead of uploading", value=not uploaded_files)

st.markdown('<div class="section-label">03 — Run</div>', unsafe_allow_html=True)
run = st.button("Screen candidates →")

# ---------------------------------------------------------------------------
# RUN PIPELINE
# ---------------------------------------------------------------------------
if run:
    if not jd_text or not jd_text.strip():
        st.error("Add a job description first.")
        st.stop()
    if not os.environ.get(_required_key):
        st.error(f"Set {_required_key} in your .env file first.")
        st.stop()

    if use_sample_resumes:
        resumes_folder = "data/resumes"
    else:
        if not uploaded_files:
            st.error("Upload at least one resume, or check 'use sample resumes'.")
            st.stop()
        tmp_dir = tempfile.mkdtemp()
        for f in uploaded_files:
            (Path(tmp_dir) / f.name).write_bytes(f.getbuffer())
        resumes_folder = tmp_dir

    progress_bar = st.progress(0, text="Starting...")

    def update_progress(current, total, filename):
        progress_bar.progress(current / total, text=f"Processing {filename} ({current}/{total})")

    with st.spinner("Reading files and consulting the model..."):
        results = screen_resumes(jd_text, resumes_folder, progress_callback=update_progress)

    progress_bar.empty()
    st.session_state["results"] = results

# ---------------------------------------------------------------------------
# RESULTS
# ---------------------------------------------------------------------------
if "results" in st.session_state:
    results = st.session_state["results"]
    st.markdown(f'<div class="section-label">Shortlist — {len(results)} candidates ranked</div>', unsafe_allow_html=True)

    for r in results:
        rank_class = "rank-1" if r["rank"] == 1 else ""
        skills_html = "".join(f'<span class="skill-chip">{s}</span>' for s in r["skills"][:10])
        flags_html = ""
        if r["red_flags"]:
            flags_html = '<div class="red-flag">⚑ ' + " · ".join(r["red_flags"]) + '</div>'

        st.markdown(f"""
        <div class="candidate-card {rank_class}">
            <div class="candidate-row">
                <div>
                    <span class="candidate-rank">CASE #{r['rank']:02d}</span><br>
                    <span class="candidate-name">{r['filename']}</span>
                </div>
                <div style="text-align: right;">
                    <div class="candidate-score">{r['score']}</div>
                    <div class="candidate-confidence">{r['confidence']} confidence</div>
                </div>
            </div>
            <div class="candidate-reasoning">{r['reasoning']}</div>
            <div style="margin-top: 0.7rem;">{skills_html}</div>
            {flags_html}
        </div>
        """, unsafe_allow_html=True)

    # Export
    import json
    st.download_button(
        "Download results as JSON",
        data=json.dumps(results, indent=2),
        file_name="shortlist_results.json",
        mime="application/json",
    )
