#!/usr/bin/env python3
"""
Job Scraper AI — fetch remote jobs from RemoteOK + Google, filter to entry/mid-level,
summarize with LLM, export to CSV.
"""
import argparse
import logging
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.config import PROJECT_ROOT, load_config
from src.llm import process_jobs_parallel
from src.scraper import fetch_jobs

_env_path = PROJECT_ROOT / ".env"
load_dotenv(_env_path)


def setup_logging(verbose=False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Fetch remote jobs (RemoteOK + Google), filter entry/mid-level, summarize with AI, save to CSV."
    )
    parser.add_argument("--limit", type=int, default=None, metavar="N", help="Max jobs to send to LLM")
    parser.add_argument("--days", type=int, default=None, metavar="N", help="Only jobs from last N days")
    parser.add_argument("--output", "-o", type=str, default=None, metavar="FILE", help="Output CSV path")
    parser.add_argument("--verbose", "-v", action="store_true", help="Debug logging")
    args = parser.parse_args()

    setup_logging(verbose=args.verbose)
    log = logging.getLogger(__name__)

    cli_overrides = {}
    if args.days is not None:
        cli_overrides["days"] = args.days
    if args.limit is not None:
        cli_overrides["limit"] = args.limit
    if args.output is not None:
        cli_overrides["output"] = args.output

    config = load_config(cli_overrides)
    scraper_cfg = config["scraper"]
    scraper_cfg["serpapi_key"] = os.getenv("SERPAPI_KEY") or ""

    output_cfg = config["output"]
    output_path = Path(output_cfg.get("path") or output_cfg.get("default_filename", "jobs_last_24h.csv"))

    log.info("Fetching jobs (sources: %s, level_filter: %s)...", scraper_cfg.get("sources"), scraper_cfg.get("level_filter"))
    try:
        jobs, total_raw, stats = fetch_jobs(config)
    except Exception as e:
        log.error("Fetch failed: %s", e)
        sys.exit(1)

    log.info("Total raw: %s; after dedupe + level filter: %s (by source: %s)", total_raw, len(jobs), stats)
    if not jobs:
        log.warning("No jobs. Saving empty CSV.")
        pd.DataFrame(columns=["title", "company", "posted", "source", "ai_summary"]).to_csv(output_path, index=False)
        log.info("Saved 0 rows to %s", output_path)
        return

    config["llm"]["limit"] = cli_overrides.get("limit") or config["llm"].get("limit")
    if config["llm"]["limit"] is not None and len(jobs) > config["llm"]["limit"]:
        log.info("Processing first %s jobs (--limit).", config["llm"]["limit"])

    def progress(i, total, title):
        log.info("Processing job %s/%s: %s...", i, total, (title or "")[:50])

    processed = process_jobs_parallel(jobs, config, progress_callback=progress)

    for p in processed:
        if hasattr(p.get("posted"), "isoformat"):
            p["posted"] = p["posted"].isoformat()

    df = pd.DataFrame(processed)
    df.to_csv(output_path, index=False)
    log.info("Done. Saved %s jobs to %s", len(processed), output_path)


if __name__ == "__main__":
    main()
