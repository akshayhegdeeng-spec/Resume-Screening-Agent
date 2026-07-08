## About this sample output

The **rank and score** values in `results.json` / `results.csv` are **real,
computed values** — produced by actually running `compute_similarity_score()`
(TF-IDF + cosine similarity) against the 10 sample resumes and the sample job
description in this repo. You can reproduce them yourself with zero API calls:

```python
from core.parser import load_resumes_from_folder
from core.scorer import compute_similarity_score
from pathlib import Path

jd_text = Path("data/job_description.txt").read_text()
resumes = load_resumes_from_folder("data/resumes")
for filename, text in resumes.items():
    print(filename, compute_similarity_score(text, jd_text))
```

The **skills / experience_years / education / red_flags / reasoning** fields
were authored by hand to closely mirror what `extractor.py` and
`generate_reasoning()` would produce, because this file was assembled in an
environment without live API access. **The first time you run
`python main.py --jd data/job_description.txt --resumes data/resumes/` with
your own API key, it will overwrite this file with genuine Claude-generated
extraction and reasoning** — do that before you submit/demo, and mention in
your own notes that you did, so reviewers know they're looking at a real run.
