from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "dummy-secret")
os.environ.setdefault("API_KEY", "dummy-api-key")

from backend.app.jobs import JobManager, JobState


def test_get_latest_job_empty() -> None:
    JobManager._jobs = {}
    assert JobManager.get_latest_job() is None


def test_get_latest_job_single() -> None:
    JobManager._jobs = {}
    job1 = JobState(job_id="123", url="https://example.com/1")
    JobManager._jobs["123"] = job1

    latest = JobManager.get_latest_job()
    assert latest is not None
    assert latest.job_id == "123"
    assert latest.url == "https://example.com/1"


def test_get_latest_job_multiple() -> None:
    JobManager._jobs = {}
    job1 = JobState(job_id="123", url="https://example.com/1")
    job2 = JobState(job_id="456", url="https://example.com/2")
    JobManager._jobs["123"] = job1
    JobManager._jobs["456"] = job2

    latest = JobManager.get_latest_job()
    assert latest is not None
    assert latest.job_id == "456"
    assert latest.url == "https://example.com/2"
