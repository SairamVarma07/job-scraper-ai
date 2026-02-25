# Job Scraper AI — Change Documentation

This document summarizes all changes made to the project from the initial script to the current version.

---

## Overview of changes

| Phase | What changed |
|-------|----------------|
| **Initial** | Single script: RemoteOK HTML scrape, 24h filter, OpenAI summarization, CSV. |
| **OpenRouter** | Switched to OpenRouter API (base_url + key); fixed .env loading from script dir. |
| **Reliability** | RemoteOK JSON API instead of HTML; 7-day window; date/timezone fixes. |
| **Refinement** | `src/` package, config.yaml, CLI, parallel LLM, logging, tests, summary script. |
| **Performance** | Concurrency 10, request timeout 45s, config comments. |
| **Multi-source** | RemoteOK + Google Jobs (SerpAPI); entry/mid-level filter; dedupe; `source` in CSV. |

---

## 1. Data sources

| Before | After |
|--------|--------|
| RemoteOK only (HTML then JSON) | **RemoteOK** (free API) + **Google Jobs** (SerpAPI, optional) |

- **RemoteOK:** `fetch_remoteok(api_url, user_agent, days)` in `src/scraper.py`; returns jobs with `source: "remoteok"`.
- **Google Jobs:** `fetch_google_jobs(api_key, query, user_agent)` calls SerpAPI `engine=google_jobs`; returns jobs with `source: "google"`. Requires `SERPAPI_KEY` in `.env`.
- **Config:** `scraper.sources` (e.g. `["remoteok", "google"]`), `scraper.google_queries` (list of search strings). If `SERPAPI_KEY` is missing, Google is skipped.

---

## 2. Entry/mid-level filter

| Before | After |
|--------|--------|
| All jobs from sources | Only **entry- and mid-level** (senior+ excluded) when `level_filter: entry_mid` |

- **Excluded titles:** Senior, Sr., Staff, Principal, Lead Engineer, Director, VP, Vice President, Head of, Architect, Fellow, Distinguished (regex in `src/scraper.py`).
- **Config:** `scraper.level_filter: "entry_mid"` (default). Set to `""` or remove to keep all levels.
- **Function:** `is_entry_or_mid_level(title)` used inside `fetch_jobs()` after merge/dedupe.

---

## 3. Scraper API

| Before | After |
|--------|--------|
| `fetch_jobs(api_url, user_agent, days)` → `(jobs, total_raw)` | `fetch_jobs(config)` → `(jobs, total_raw, stats)` |

- **Config-driven:** Sources, days, level filter, Google queries, and SerpAPI key (injected from env in main) come from `config["scraper"]`.
- **stats:** Dict like `{"remoteok": 100, "google": 50}` for logging.
- **Dedupe:** Merged list is deduped by `(title, company)` before level filter.

---

## 4. Project structure

| Component | Role |
|-----------|------|
| `job_scraper.py` | CLI entry point (argparse), loads config, calls `fetch_jobs` + `process_jobs_parallel`, writes CSV. |
| `config.yaml` | Defaults: sources, level_filter, google_queries, days, limit, model, concurrency, timeout, output path. |
| `src/config.py` | `load_config(cli_overrides)` — YAML + CLI overrides. |
| `src/scraper.py` | `fetch_remoteok`, `fetch_google_jobs`, `is_entry_or_mid_level`, `fetch_jobs`. |
| `src/llm.py` | `get_client`, `summarize_job`, `process_jobs_parallel` (ThreadPoolExecutor, retries, timeout). |
| `scripts/summary_report.py` | Reads CSV, prints count, top companies, sample titles. |
| `tests/test_scraper.py` | Tests for level filter, RemoteOK fetch, job structure, `fetch_jobs(config)`. |

---

## 5. Configuration (config.yaml)

| Section | Key | Description |
|---------|-----|-------------|
| scraper | api_url | RemoteOK API URL. |
| scraper | user_agent | HTTP User-Agent. |
| scraper | days | Only jobs from last N days (RemoteOK). |
| scraper | sources | List: `remoteok`, `google`. |
| scraper | level_filter | `entry_mid` or empty. |
| scraper | google_queries | List of search strings for Google Jobs. |
| llm | model | OpenRouter model id. |
| llm | max_tokens | Max tokens per completion. |
| llm | concurrency | Parallel LLM requests (default 10). |
| llm | timeout | Request timeout in seconds (default 45). |
| llm | max_retries | Retries per job on failure. |
| llm | limit | Max jobs to send to LLM. |
| output | default_filename | Default CSV path. |

---

## 6. Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| OPENROUTER_API_KEY | Yes | OpenRouter API key for summarization. |
| SERPAPI_KEY | No | Enables Google Jobs; omit to use only RemoteOK. |

---

## 7. CLI

| Option | Effect |
|--------|--------|
| `--limit N` | Override `llm.limit`. |
| `--days N` | Override `scraper.days`. |
| `--output FILE` / `-o` | Override output CSV path. |
| `--verbose` / `-v` | Enable debug logging. |

---

## 8. Output CSV

Columns: **title**, **company**, **posted** (ISO string), **source** (`remoteok` | `google`), **ai_summary**.

---

## 9. Tests

- `test_entry_mid_level_filter` — `is_entry_or_mid_level()` includes/excludes expected titles.
- `test_filter_jobs_by_days` — `fetch_remoteok()` returns only jobs within `days`.
- `test_job_structure` — Each job has title, company, posted, source.
- `test_fetch_jobs_config_remoteok_only` — `fetch_jobs(config)` with only RemoteOK returns merged list and stats.

Run: `pytest tests/ -v`

---

## 10. Files added/updated (summary)

- **Added:** `config.yaml`, `src/__init__.py`, `src/config.py`, `src/scraper.py` (multi-source + level filter), `src/llm.py`, `scripts/summary_report.py`, `tests/__init__.py`, `tests/test_scraper.py`, `DOCUMENTATION.md`, `QUICKSTART.md`.
- **Updated:** `job_scraper.py` (CLI + src), `requirements.txt` (pyyaml, pytest; removed beautifulsoup4), `README.md`, `.env.example` (SERPAPI_KEY), `.gitignore` (`.pytest_cache/`).
