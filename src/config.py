"""Load configuration from config.yaml and environment."""
import os
from pathlib import Path

import yaml

# Project root (parent of src/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


def load_config(cli_overrides=None):
    """Load config from config.yaml and apply CLI overrides."""
    defaults = {
        "scraper": {
            "api_url": "https://remoteok.com/api",
            "user_agent": "Mozilla/5.0 (compatible; JobScraper/2.0)",
            "days": 7,
            "sources": ["remoteok", "google"],
            "level_filter": "entry_mid",
            "google_queries": [
                "entry level software engineer",
                "mid level software engineer",
            ],
        },
        "llm": {
            "model": "moonshotai/kimi-k2.5",
            "max_tokens": 500,
            "concurrency": 10,
            "max_retries": 2,
            "limit": 10,
            "timeout": 45,
        },
        "output": {"default_filename": "jobs_last_24h.csv"},
    }
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, encoding="utf-8") as f:
            file_config = yaml.safe_load(f) or {}
        for key in defaults:
            if key in file_config and isinstance(file_config[key], dict):
                defaults[key].update(file_config[key])
    overrides = cli_overrides or {}
    if "days" in overrides:
        defaults["scraper"]["days"] = overrides["days"]
    if "limit" in overrides:
        defaults["llm"]["limit"] = overrides["limit"]
    if "output" in overrides:
        defaults["output"]["path"] = overrides["output"]
    if "model" in overrides:
        defaults["llm"]["model"] = overrides["model"]
    return defaults
