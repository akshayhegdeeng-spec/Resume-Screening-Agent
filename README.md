# Case File — Resume Screening Agent

An AI agent that takes a job description and a folder of resumes, and returns
a ranked, scored shortlist with plain-English reasoning for every candidate —
via a CLI or a Streamlit web UI.

> **My agent takes** a job description + a batch of resumes **and produces**
> a ranked shortlist with a transparent match score, a confidence label, and
> a short human-readable explanation for each candidate.

---

## What makes this different from a basic "ask the LLM for a score" screener

- **The match score is not an LLM guess.** It's computed with TF-IDF +
  cosine similarity — a deterministic, auditable calculation (same inputs
  always produce the same score). The LLM is only used for what LLMs are
  good at: extracting structured fields and writing the plain-English
  reasoning. See [Scoring Method](#scoring-method) below.
- **Bias-aware by design.** The extraction prompt explicitly excludes name,
  age, gender, and graduation-year-as-age-proxy from what gets pulled out of
  the resume, and the reasoning step only ever sees the *extracted fields*,
  never the raw resume text — so it structurally cannot comment on anything
  it wasn't given.
- **Red-flag detection**, not just scoring — the agent surfaces observable
  patterns (unexplained gaps, missing dates) without speculating on causes.
- **A confidence label**, separate from the score — flags when extracted
  data was too thin to trust the score (e.g. a resume that failed to parse
  cleanly), instead of silently presenting a possibly-garbage number as fact.

---

## Setup

### 1. Requirements
- Python 3.9+
- An API key from **one** of:
  - **Groq (free, no billing required)** — [console.groq.com/keys](https://console.groq.com/keys)
  - **Anthropic (paid, requires billing credit)** — [console.anthropic.com](https://console.anthropic.com/settings/keys)

This project defaults to Groq so it can be run entirely for free. Swap to
Anthropic/Claude by changing one line in `.env` — see below.

### 2. Install
```bash
git clone <your-repo-url>
cd resume-screener
pip install -r requirements.txt
```

### 3. Configure your API key
```bash
cp .env.example .env
```
Then edit `.env`:
```
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_actual_key_here
```
To use Claude instead, change `LLM_PROVIDER=anthropic` and set `ANTHROPIC_API_KEY` instead.

---

## Running it

### Option A — Web UI (recommended for demoing)
```bash
streamlit run app.py
```
Opens in your browser. Check "Use the 10 sample resumes" and click
**Screen candidates →** for an instant demo, or upload your own PDF/DOCX/TXT
resumes and paste in a job description.

### Option B — Command line
```bash
python main.py --jd data/job_description.txt --resumes data/resumes/
```
Outputs `sample_output/results.json` and `sample_output/results.csv`, and
prints the top 3 candidates to the terminal.

---

## Project structure

```
resume-screener/
├── app.py                  # Streamlit UI
├── main.py                 # CLI entry point
├── core/
│   ├── parser.py            # Reads PDF/DOCX/TXT resumes into raw text
│   ├── extractor.py         # Claude call: raw text -> structured JSON fields
│   ├── scorer.py             # TF-IDF similarity score + Claude reasoning
│   └── pipeline.py          # Wires parse -> extract -> score -> rank together
├── data/
│   ├── job_description.txt  # Sample JD
│   └── resumes/              # 10 sample resumes (mixed PDF/DOCX/TXT)
├── sample_output/
│   └── results.json/.csv     # Example output from a real run (see below)
├── requirements.txt
└── .env.example
```

---

## Scoring method

Each candidate gets three independent signals, kept separate on purpose so a
recruiter can trust and audit each one individually:

| Signal | How it's computed | Why |
|---|---|---|
| **Match score (0–100)** | TF-IDF vectorizes the JD and resume text, then cosine similarity measures word-overlap-weighted closeness between them. | Deterministic and free — same resume + same JD always gives the same number. No LLM randomness in the number that ranks people. |
| **Confidence label** | Rule-based: "Low" if extraction found zero skills (usually a parsing problem, not a real signal), otherwise High/Medium/Low based on score thresholds. | Prevents the tool from presenting a shaky number with false authority. |
| **Reasoning (2–3 sentences)** | Claude, given *only* the extracted structured fields (never raw resume text or the score itself), explains specific overlaps and gaps. | This is where judgment belongs — in language, not in the ranking number. |

**Extraction** (skills, years of experience, education, roles, red flags) is
a separate Claude call per resume with a strict system prompt that forbids
inventing information and forbids extracting protected characteristics.

---

## Sample inputs / outputs

- Job description: [`data/job_description.txt`](data/job_description.txt) — a
  mid-level Backend Engineer role.
- Resumes: [`data/resumes/`](data/resumes/) — 10 resumes spanning a strong
  match, a senior over-qualified match, a weak/off-domain match (graphic
  designer), a resume with an unexplained employment gap, and a recent
  graduate — chosen to demonstrate the ranking actually discriminates
  between fits rather than scoring everything similarly.
- Example output: [`sample_output/results.json`](sample_output/results.json)
  and [`sample_output/results.csv`](sample_output/results.csv) — generated by
  running `python main.py --jd data/job_description.txt --resumes data/resumes/`.

---

## Tradeoffs and what I'd improve with more time

- **Groq (free) vs. Claude (paid) as the LLM provider.** The pipeline is
  provider-agnostic via `core/llm_client.py` — one env var switches between
  them with no code changes. Groq's free Llama models are noticeably fast
  and cost nothing, which matters for a project like this run many times
  during development; Claude tends to follow the strict JSON-only /
  no-preamble instructions in the prompts slightly more reliably in my
  testing. For a production deployment I'd default to Claude for extraction
  accuracy and keep Groq as a low-cost fallback for high-volume batches.
- **TF-IDF vs. embeddings.** TF-IDF is transparent and free but purely
  lexical — it won't recognize that "ML" and "machine learning" mean the
  same thing, or that "led a team of 5" implies management experience. With
  more time I'd add a second, embedding-based similarity signal (e.g.
  `voyage-3` or `text-embedding-3`) and show both scores side by side, so a
  recruiter gets the auditable score *and* a semantic one.
- **No OCR for scanned/image-based PDFs.** `pypdf` only extracts real text
  layers. A resume that's a scanned image will fail to parse — the agent
  reports this clearly rather than silently returning an empty score, but
  it can't recover the content. Adding an OCR fallback (e.g. Tesseract) is
  the natural next step.
- **Per-resume LLM calls, not batched.** Each resume makes 2 API calls
  (extract + reason), so a 50-resume batch is 100 calls — fine for the
  10-resume demo scale here but slow and costlier at real hiring-funnel
  volume. I'd batch extraction with Claude's Batch API for large runs.
- **`experience_years` is model-estimated, not independently verified.**
  Claude infers total experience from listed role dates. It's usually right
  but can be wrong for messy or non-chronological resumes; I display it as
  extracted rather than pretending it's ground truth.
- **No persistent storage.** Results exist only for the current run/session.
  A production version would log every run to SQLite so a hiring manager
  could revisit past screenings without re-running the pipeline (and re-
  paying for API calls).
- **Single JD at a time.** Real recruiting teams screen against multiple
  open reqs simultaneously; the UI doesn't yet support comparing one resume
  pool against several JDs in one pass.

---

## Known limitations (being upfront)

- Image-only/scanned PDFs will fail to parse (see above).
- The confidence label is a simple heuristic, not a calibrated statistical
  measure.
- Extraction quality depends on resume formatting — extremely unconventional
  layouts (e.g. heavy graphic-design resumes with skills embedded in images)
  will extract poorly.
