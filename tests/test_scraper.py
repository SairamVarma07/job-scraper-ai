"""Tests for job filtering and structure (no real API or LLM calls)."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.scraper import fetch_remoteok, fetch_jobs, is_entry_or_mid_level


def test_entry_mid_level_filter():
    """Exclude senior+ titles; keep entry/mid."""
    assert is_entry_or_mid_level("Software Engineer") is True
    assert is_entry_or_mid_level("Entry Level Developer") is True
    assert is_entry_or_mid_level("Mid Level Software Engineer") is True
    assert is_entry_or_mid_level("Junior Backend Engineer") is True
    assert is_entry_or_mid_level("Senior Software Engineer") is False
    assert is_entry_or_mid_level("Staff Engineer") is False
    assert is_entry_or_mid_level("Principal Engineer") is False
    assert is_entry_or_mid_level("Lead Engineer") is False
    assert is_entry_or_mid_level("Director of Engineering") is False


def test_filter_jobs_by_days():
    """When RemoteOK returns mock data, only jobs within `days` are included."""
    mock_response = [
        {"position": "Dev", "company": "Acme", "epoch": 0},
    ]
    now = datetime.now(timezone.utc)
    epoch_now = int(now.timestamp())
    epoch_2_days_ago = int((now.timestamp() - 2 * 24 * 3600))
    mock_response.extend([
        {"position": "Engineer", "company": "A", "epoch": epoch_now},
        {"position": "Designer", "company": "B", "epoch": epoch_2_days_ago},
        {"position": "Old Job", "company": "C", "epoch": int(now.timestamp() - 10 * 24 * 3600)},
    ])

    with patch("src.scraper.requests.get") as mock_get:
        mock_get.return_value.json.return_value = mock_response
        mock_get.return_value.raise_for_status = lambda: None
        jobs, total_raw = fetch_remoteok("https://example.com/api", "TestAgent", days=7)

    assert total_raw == 4
    assert len(jobs) == 2
    titles = {j["title"] for j in jobs}
    assert "Engineer" in titles
    assert "Designer" in titles
    assert "Old Job" not in titles
    assert all(j.get("source") == "remoteok" for j in jobs)


def test_job_structure():
    """Each job has title, company, posted, source."""
    now = datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    mock_response = [{"position": "Python Dev", "company": "PyCo", "epoch": epoch}]
    with patch("src.scraper.requests.get") as mock_get:
        mock_get.return_value.json.return_value = mock_response
        mock_get.return_value.raise_for_status = lambda: None
        jobs, _ = fetch_remoteok("https://x.com", "A", days=7)
    assert len(jobs) == 1
    job = jobs[0]
    assert job["title"] == "Python Dev"
    assert job["company"] == "PyCo"
    assert job["posted"] == datetime.fromtimestamp(epoch, tz=timezone.utc)
    assert job["source"] == "remoteok"


def test_fetch_jobs_config_remoteok_only():
    """fetch_jobs(config) with only remoteok source returns merged list and stats."""
    config = {
        "scraper": {
            "sources": ["remoteok"],
            "level_filter": "",
            "days": 7,
            "api_url": "https://remoteok.com/api",
            "user_agent": "Test",
        },
    }
    now = datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    mock_response = [{"position": "Software Engineer", "company": "Co", "epoch": epoch}]
    with patch("src.scraper.fetch_remoteok") as mock_ro:
        mock_ro.return_value = (
            [{"title": "Software Engineer", "company": "Co", "posted": now, "source": "remoteok"}],
            1,
        )
        jobs, total_raw, stats = fetch_jobs(config)
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Software Engineer"
    assert stats.get("remoteok") == 1
