#!/usr/bin/env python3
"""
Read jobs CSV and print a short summary (count, top companies, sample titles).
Generates a simple text report to stdout.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

# Allow running from project root
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description="Summarize jobs CSV.")
    parser.add_argument(
        "csv",
        nargs="?",
        default=ROOT / "jobs_last_24h.csv",
        help="Path to jobs CSV (default: jobs_last_24h.csv)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top companies/titles to show (default: 5)",
    )
    args = parser.parse_args()
    path = Path(args.csv)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    df = pd.read_csv(path)
    if df.empty:
        print("No jobs in CSV.")
        return
    n = len(df)
    print(f"# Jobs summary\n")
    print(f"Total jobs: {n}\n")
    if "company" in df.columns:
        top_companies = df["company"].value_counts().head(args.top)
        print("Top companies by count:")
        for company, count in top_companies.items():
            print(f"  - {company}: {count}")
        print()
    if "title" in df.columns:
        print("Sample titles:")
        for t in df["title"].head(args.top).tolist():
            print(f"  - {t[:70]}{'...' if len(str(t)) > 70 else ''}")
    if "ai_summary" in df.columns:
        filled = df["ai_summary"].dropna()
        filled = filled[filled.astype(str).str.strip() != ""]
        print(f"\nJobs with AI summary: {len(filled)}/{n}")


if __name__ == "__main__":
    main()
