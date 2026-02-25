"""Fetch and filter remote jobs from multiple sources (RemoteOK, Google via SerpAPI)."""
import logging
import re
from datetime import datetime, timedelta, timezone

import requests

logger = logging.getLogger(__name__)

# Titles containing these (case-insensitive) are excluded — senior+ only
SENIOR_LEVEL_PATTERN = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead\s+engineer|director|vp\s|vice\s+president|"
    r"head\s+of|architect|fellow|distinguished)\b",
    re.IGNORECASE,
)


def is_entry_or_mid_level(title):
    """
    Return True if the job title looks like entry or mid-level (exclude senior+).
    """
    if not title or not title.strip():
        return False
    return SENIOR_LEVEL_PATTERN.search(title) is None


def fetch_remoteok(api_url, user_agent, days):
    """
    Fetch jobs from RemoteOK API; return those posted within the last `days` days.
    Returns list of dicts with keys: title, company, posted, source.
    """
    headers = {"User-Agent": user_agent}
    try:
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        logger.error("Failed to fetch RemoteOK: %s", e)
        raise

    data = response.json()
    if not isinstance(data, list):
        logger.warning("RemoteOK: unexpected response format")
        return [], 0

    raw_jobs = [
        x
        for x in data
        if isinstance(x, dict) and "position" in x and "epoch" in x
    ]
    cutoff_epoch = int(
        (datetime.now(timezone.utc) - timedelta(days=days)).timestamp()
    )
    jobs = []
    for j in raw_jobs:
        if j.get("epoch", 0) < cutoff_epoch:
            continue
        try:
            posted = datetime.fromtimestamp(j["epoch"], tz=timezone.utc)
        except (KeyError, TypeError, OSError) as e:
            logger.debug("Skip job (bad epoch): %s", e)
            continue
        title = (j.get("position") or "").strip()
        company = (j.get("company") or "").strip()
        if not title:
            continue
        jobs.append({
            "title": title,
            "company": company,
            "posted": posted,
            "source": "remoteok",
        })
    return jobs, len(raw_jobs)


def _parse_posted_ago(text):
    """Parse '2 days ago', '9 hours ago' to approximate datetime; else None."""
    if not text or not isinstance(text, str):
        return None
    text = text.strip().lower()
    now = datetime.now(timezone.utc)
    if "hour" in text:
        try:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(hours=min(n, 24 * 7))
        except (AttributeError, ValueError):
            return now
    if "day" in text:
        try:
            n = int(re.search(r"\d+", text).group())
            return now - timedelta(days=min(n, 365))
        except (AttributeError, ValueError):
            return now
    if "week" in text:
        try:
            n = int(re.search(r"\d+", text).group() or "1")
            return now - timedelta(weeks=min(int(n), 52))
        except (AttributeError, ValueError):
            return now
    return now


def fetch_google_jobs(api_key, query, user_agent):
    """
    Fetch jobs from Google (via SerpAPI). Returns list of dicts: title, company, posted, source.
    """
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_jobs",
        "q": query,
        "api_key": api_key,
    }
    headers = {"User-Agent": user_agent}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        logger.error("Failed to fetch Google Jobs (SerpAPI): %s", e)
        raise

    data = response.json()
    jobs_container = data.get("jobs_results") or {}
    raw = jobs_container.get("jobs") if isinstance(jobs_container, dict) else []
    if not isinstance(raw, list):
        raw = []

    jobs = []
    for j in raw:
        if not isinstance(j, dict):
            continue
        title = (j.get("title") or "").strip()
        company = (j.get("company_name") or j.get("company") or "").strip()
        if not title:
            continue
        ext = j.get("detected_extensions") or {}
        if not isinstance(ext, dict):
            ext = {}
        posted_at = ext.get("posted_at")
        if not posted_at and isinstance(j.get("extensions"), list) and j["extensions"]:
            posted_at = j["extensions"][0]
        posted = _parse_posted_ago(posted_at) or datetime.now(timezone.utc)
        jobs.append({
            "title": title,
            "company": company,
            "posted": posted,
            "source": "google",
        })
    return jobs, len(raw)


def fetch_jobs(config):
    """
    Fetch from all enabled sources (RemoteOK, Google), merge, dedupe by (title, company),
    and apply entry/mid-level filter if configured.
    Returns (jobs_list, stats_dict) where stats has source -> total_raw count.
    """
    scraper = config.get("scraper", {})
    sources = scraper.get("sources") or ["remoteok"]
    if isinstance(sources, str):
        sources = [s.strip() for s in sources.split(",") if s.strip()]
    level_filter = (scraper.get("level_filter") or "").strip().lower() == "entry_mid"
    days = max(1, int(scraper.get("days") or 7))
    api_url = scraper.get("api_url") or "https://remoteok.com/api"
    user_agent = scraper.get("user_agent") or "Mozilla/5.0 (compatible; JobScraper/2.0)"
    google_queries = scraper.get("google_queries") or [
        "entry level software engineer",
        "mid level software engineer",
    ]
    serpapi_key = scraper.get("serpapi_key") or ""

    all_jobs = []
    stats = {}

    if "remoteok" in sources:
        try:
            jobs_ro, total_ro = fetch_remoteok(api_url, user_agent, days)
            all_jobs.extend(jobs_ro)
            stats["remoteok"] = total_ro
            logger.info("RemoteOK: %s jobs in last %s days", len(jobs_ro), days)
        except Exception as e:
            logger.exception("RemoteOK failed: %s", e)
            stats["remoteok"] = 0

    if "google" in sources and serpapi_key:
        for q in google_queries:
            try:
                jobs_go, total_go = fetch_google_jobs(serpapi_key, q, user_agent)
                all_jobs.extend(jobs_go)
                stats["google"] = stats.get("google", 0) + total_go
            except Exception as e:
                logger.exception("Google Jobs (q=%r) failed: %s", q, e)
        if "google" not in stats:
            stats["google"] = 0
    elif "google" in sources and not serpapi_key:
        logger.warning("Google source enabled but SERPAPI_KEY not set; skipping Google Jobs.")

    # Dedupe by (title, company)
    seen = set()
    unique = []
    for j in all_jobs:
        key = (j.get("title") or "").strip(), (j.get("company") or "").strip()
        if not key[0]:
            continue
        if key in seen:
            continue
        seen.add(key)
        if level_filter and not is_entry_or_mid_level(j.get("title")):
            continue
        unique.append(j)

    total_raw = sum(stats.values())
    return unique, total_raw, stats
