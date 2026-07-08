"""
parser.py
---------
Job: take a resume file (PDF, DOCX, or TXT) and return its raw text.

This is the "reading" step. It knows NOTHING about skills, scoring, or AI.
It just turns a file on disk into a plain Python string. Keeping this
separate from the AI logic means we can swap file formats in and out
without touching anything downstream.
"""

from pathlib import Path
from pypdf import PdfReader
from docx import Document


def parse_resume(filepath: str) -> str:
    """
    Reads a resume file and returns its text content as a single string.
    Supports .pdf, .docx, and .txt files. Raises ValueError for anything else.
    """
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _parse_pdf(path)
    elif suffix == ".docx":
        return _parse_docx(path)
    elif suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    else:
        raise ValueError(
            f"Unsupported file type '{suffix}' for {path.name}. "
            "Supported types: .pdf, .docx, .txt"
        )


def _parse_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    text_chunks = []
    for page in reader.pages:
        extracted = page.extract_text() or ""
        text_chunks.append(extracted)
    text = "\n".join(text_chunks).strip()

    if not text:
        # Common failure mode: the PDF is a scanned image, not real text.
        # We surface this clearly rather than silently returning "".
        raise ValueError(
            f"No extractable text found in {path.name}. "
            "It may be a scanned/image-based PDF (would need OCR, which "
            "this project does not implement — see README known limitations)."
        )
    return text


def _parse_docx(path: Path) -> str:
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    # Resumes often put content in tables (e.g. skills grids, date/role tables)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text)

    return "\n".join(paragraphs).strip()


def load_resumes_from_folder(folder_path: str) -> dict:
    """
    Loads every supported resume file in a folder.
    Returns {filename: raw_text}. Skips and warns on files that fail to parse
    instead of crashing the whole batch (one bad resume shouldn't kill the run).
    """
    folder = Path(folder_path)
    supported = {".pdf", ".docx", ".txt"}
    results = {}

    for file in sorted(folder.iterdir()):
        if file.suffix.lower() not in supported:
            continue
        try:
            results[file.name] = parse_resume(str(file))
        except ValueError as e:
            print(f"  [skipped] {file.name}: {e}")

    return results
