"""
main.py
-------
Command-line entry point. Run this if you don't want the web UI.

Usage:
    python main.py --jd data/job_description.txt --resumes data/resumes/
"""

import argparse
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from core.pipeline import screen_resumes

load_dotenv()  # reads .env file into environment variables


def main():
    parser = argparse.ArgumentParser(description="Resume Screening Agent")
    parser.add_argument("--jd", required=True, help="Path to job description .txt file")
    parser.add_argument("--resumes", required=True, help="Path to folder of resumes")
    parser.add_argument("--out", default="sample_output/results", help="Output path prefix (no extension)")
    args = parser.parse_args()

    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()
    required_key = "GROQ_API_KEY" if provider == "groq" else "ANTHROPIC_API_KEY"
    if not os.environ.get(required_key):
        raise SystemExit(
            f"LLM_PROVIDER is '{provider}' but {required_key} is not set. "
            "Copy .env.example to .env and add your key, or export it in your shell."
        )

    jd_text = Path(args.jd).read_text(encoding="utf-8")

    def show_progress(current, total, filename):
        print(f"  [{current}/{total}] processing {filename}...")

    print(f"Screening resumes in '{args.resumes}' against '{args.jd}'...")
    results = screen_resumes(jd_text, args.resumes, progress_callback=show_progress)

    out_json = f"{args.out}.json"
    out_csv = f"{args.out}.csv"
    Path(out_json).parent.mkdir(parents=True, exist_ok=True)

    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)

    # Flatten list fields for CSV readability
    csv_rows = []
    for r in results:
        row = dict(r)
        row["skills"] = ", ".join(row["skills"])
        row["roles"] = " | ".join(row["roles"])
        row["red_flags"] = "; ".join(row["red_flags"]) if row["red_flags"] else ""
        csv_rows.append(row)
    pd.DataFrame(csv_rows).to_csv(out_csv, index=False)

    print(f"\nDone. {len(results)} resumes ranked.")
    print(f"  JSON: {out_json}")
    print(f"  CSV:  {out_csv}\n")

    print("Top 3 candidates:")
    for r in results[:3]:
        print(f"  #{r['rank']} {r['filename']} — score {r['score']} ({r['confidence']} confidence)")


if __name__ == "__main__":
    main()
