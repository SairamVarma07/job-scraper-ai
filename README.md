# AI Job Scraper

Fetch **entry- and mid-level software engineer** jobs from [RemoteOK](https://remoteok.com) and [Google Jobs](https://www.google.com/search?q=jobs) (via SerpAPI), summarize each with an LLM via [OpenRouter](https://openrouter.ai), and export to CSV.

**→ New here? See [QUICKSTART.md](QUICKSTART.md) to run in a few minutes.**

## What it does

- **Scrapes** from two sources: **RemoteOK** (free API) and **Google Jobs** (optional, via [SerpAPI](https://serpapi.com/google-jobs-results)).
- **Filters** to **entry- and mid-level only** (excludes Senior, Staff, Principal, Lead, Director, etc.) and to the last N days (default 7).
- **Summarizes** each job with an LLM (2-line summary + top 5 skills) using OpenRouter.
- **Saves** results to CSV (`title`, `company`, `posted`, `source`, `ai_summary`).

## Tech stack

- **Python 3** — CLI and orchestration  
- **RemoteOK API** — job listings (free)  
- **SerpAPI** — Google Jobs results (optional; requires API key)  
- **OpenRouter** — LLM summarization  
- **pandas** — CSV export  
- **PyYAML** — config  

## Design / flow

```
RemoteOK + Google Jobs (SerpAPI) → merge & dedupe → entry/mid-level filter → parallel LLM summarization → CSV
```

Configuration is loaded from `config.yaml` and overridden by CLI flags. The LLM step runs multiple jobs in parallel (configurable concurrency) with retries on failure.

## Setup

1. **Clone and enter the project**
   ```bash
   cd JobScraperAI
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Mac/Linux
   pip install -r requirements.txt
   ```

3. **Configure environment**
   - Copy `.env.example` to `.env`.
   - Set **OPENROUTER_API_KEY** (required for AI summaries).
   - Optionally set **SERPAPI_KEY** to enable Google Jobs (get a key at [serpapi.com](https://serpapi.com)).

4. **Optional:** Edit `config.yaml` to change sources (`remoteok` / `google`), `level_filter`, `google_queries`, days, limit, model, or concurrency.

## Run

**Default (uses `config.yaml`; default limit 10 jobs, last 7 days):**
```bash
python job_scraper.py
```

**CLI options:**
```bash
python job_scraper.py --limit 5 --days 3 --output my_jobs.csv
python job_scraper.py --limit 20 -o results.csv -v
```

| Option | Description |
|--------|-------------|
| `--limit N` | Max number of jobs to send to the LLM |
| `--days N` | Only include jobs from the last N days |
| `--output FILE` / `-o FILE` | Output CSV path |
| `--verbose` / `-v` | Debug logging |

Output is written to `jobs_last_24h.csv` (or the path you set with `--output`).

### Performance

- **Concurrency** (default 10) runs that many LLM requests at once, so 10 jobs finish in roughly one “batch” of latency instead of 10 sequential calls.
- In `config.yaml` you can raise `llm.concurrency` (e.g. 15) for more speed, or lower it if you get rate limits (402/429).
- `llm.timeout` (default 45s) stops stuck requests from blocking workers.
- For faster responses, try `model: "openai/gpt-4o-mini"` in `config.yaml` if your OpenRouter account supports it.

## Summary report

After generating a CSV, you can print a short summary (count, top companies, sample titles):

```bash
python scripts/summary_report.py
python scripts/summary_report.py path/to/jobs.csv --top 10
```

## Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests cover job filtering by date and expected job structure; they mock the RemoteOK API and do not call the LLM.

## Project layout

```
JobScraperAI/
├── config.yaml          # Default config (days, limit, model, concurrency)
├── job_scraper.py       # CLI entry point
├── requirements.txt
├── .env.example         # Template for OPENROUTER_API_KEY
├── src/
│   ├── config.py        # Load config.yaml + CLI overrides
│   ├── scraper.py       # Fetch and filter jobs from RemoteOK
│   └── llm.py           # OpenRouter summarization (parallel, retries)
├── scripts/
│   └── summary_report.py
└── tests/
    └── test_scraper.py
```

## Optional: run daily

On Mac/Linux you can schedule with cron, e.g. 6 AM daily:

```bash
crontab -e
```

Add (replace with your paths):

```
0 6 * * * /path/to/venv/bin/python /path/to/JobScraperAI/job_scraper.py
```

## License and attribution

- RemoteOK: [API terms](https://remoteok.com/api) — link back to RemoteOK when using their data.
- This project is for portfolio/learning use.
