"""Summarize jobs using OpenRouter (OpenAI-compatible) API with retries and error handling."""
import logging
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

from src.config import PROJECT_ROOT

logger = logging.getLogger(__name__)

_env_path = PROJECT_ROOT / ".env"
load_dotenv(_env_path)


def get_client():
    """Build OpenAI-compatible client for OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise SystemExit(
            "OPENROUTER_API_KEY not set. Create a .env file with OPENROUTER_API_KEY=..."
        )
    return OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
    )


def summarize_job(job, client, model, max_tokens, max_retries=2, timeout=45):
    """
    Return AI summary for one job. On failure returns None and logs.
    timeout: seconds to wait per request (avoids hanging on slow/stuck calls).
    """
    prompt = f"""
Summarize this job in 2 lines and list top 5 skills:
Title: {job['title']}
Company: {job['company']}
"""
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            completion = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                timeout=timeout,
            )
            content = completion.choices[0].message.content
            if content:
                return content.strip()
            last_error = ValueError("Empty response")
        except Exception as e:
            last_error = e
            logger.warning(
                "Attempt %s/%s failed for job '%s': %s",
                attempt + 1,
                max_retries + 1,
                (job.get("title") or "")[:40],
                e,
            )
            if attempt < max_retries:
                time.sleep(1.0 * (attempt + 1))
    logger.error("Skipping job after %s retries: %s", max_retries + 1, last_error)
    return None


def process_jobs_parallel(jobs, config, progress_callback=None):
    """
    Process jobs in parallel using ThreadPoolExecutor.
    progress_callback(index, total, job_title) is called before each job.
    Returns list of jobs with "ai_summary" key added (or None if failed).
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    client = get_client()
    cfg = config["llm"]
    model = cfg.get("model", "moonshotai/kimi-k2.5")
    max_tokens = cfg.get("max_tokens", 500)
    max_retries = cfg.get("max_retries", 2)
    timeout = max(10, cfg.get("timeout", 45))
    concurrency = max(1, cfg.get("concurrency", 10))
    limit = cfg.get("limit")
    if limit is not None and limit > 0:
        jobs = jobs[: int(limit)]

    results = [None] * len(jobs)
    total = len(jobs)

    def task(i, job):
        if progress_callback:
            progress_callback(i + 1, total, (job.get("title") or "")[:50])
        summary = summarize_job(
            job, client, model, max_tokens, max_retries=max_retries, timeout=timeout
        )
        job_copy = dict(job)
        job_copy["ai_summary"] = summary if summary else ""
        return i, job_copy

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(task, i, job): i for i, job in enumerate(jobs)}
        for future in as_completed(futures):
            try:
                idx, job_with_summary = future.result()
                results[idx] = job_with_summary
            except Exception as e:
                logger.exception("Worker failed: %s", e)
                idx = futures[future]
                results[idx] = dict(jobs[idx], ai_summary="")

    return [r for r in results if r is not None]
