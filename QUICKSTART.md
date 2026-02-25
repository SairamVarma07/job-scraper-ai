# Quick Start Guide

Get Job Scraper AI running in a few minutes.

---

## 1. Prerequisites

- **Python 3.10+**
- **OpenRouter API key** ([openrouter.ai](https://openrouter.ai))
- *(Optional)* **SerpAPI key** for Google Jobs ([serpapi.com](https://serpapi.com))

---

## 2. Setup (one-time)

```bash
cd JobScraperAI
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project folder:

```bash
cp .env.example .env
```

Edit `.env` and set:

```
OPENROUTER_API_KEY=your_actual_openrouter_key
```

*(Optional)* To also fetch from Google Jobs:

```
SERPAPI_KEY=your_serpapi_key
```

---

## 3. Run

```bash
python job_scraper.py
```

- Fetches entry/mid-level software engineer jobs from RemoteOK (and Google if `SERPAPI_KEY` is set).
- Summarizes up to 10 jobs (configurable) with the LLM.
- Writes **jobs_last_24h.csv** in the project folder.

---

## 4. Useful commands

| Command | What it does |
|---------|----------------|
| `python job_scraper.py --limit 5` | Process only 5 jobs. |
| `python job_scraper.py --days 3 -o my_jobs.csv` | Last 3 days, custom output file. |
| `python job_scraper.py -v` | Verbose (debug) logging. |
| `python scripts/summary_report.py` | Print summary of the default CSV. |
| `pytest tests/ -v` | Run tests. |

---

## 5. Change behavior without code

Edit **config.yaml**:

- **Only RemoteOK (no Google):** Set `sources: [remoteok]` or leave `SERPAPI_KEY` unset.
- **All seniority levels:** Set `level_filter: ""` or remove the line.
- **More/fewer jobs:** Change `llm.limit` (e.g. `20`).
- **Different search queries (Google):** Edit `google_queries` under `scraper`.

---

## 6. Troubleshooting

| Issue | Fix |
|-------|-----|
| `OPENROUTER_API_KEY not set` | Create `.env` in the project folder and add `OPENROUTER_API_KEY=...`. |
| No jobs in CSV | Check `--days` (e.g. try `--days 14`). Ensure `level_filter` isn’t excluding everything. |
| 402 / rate limit | Lower `llm.concurrency` in config or use `--limit` to process fewer jobs. |
| Google Jobs not appearing | Set `SERPAPI_KEY` in `.env` and keep `google` in `sources` in config. |

For full details, see **README.md** and **DOCUMENTATION.md**.
