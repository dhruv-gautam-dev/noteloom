from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "postgresql://user:pass@localhost:5432/db")
os.environ.setdefault("SECRET_KEY", "dummy-secret-key")
os.environ.setdefault("API_KEY", "dummy-api-key")

from backend.app.jobs import JobManager


def test_clear_jobs_normal():
    JobManager._jobs["job1"] = "some_job"
    JobManager._subscribers["job1"] = ["sub1"]
    assert len(JobManager._jobs) > 0
    assert len(JobManager._subscribers) > 0

    JobManager.clear_jobs()

    assert len(JobManager._jobs) == 0
    assert len(JobManager._subscribers) == 0


def test_clear_jobs_already_empty():
    JobManager._jobs.clear()
    JobManager._subscribers.clear()
    assert len(JobManager._jobs) == 0
    assert len(JobManager._subscribers) == 0

    JobManager.clear_jobs()

    assert len(JobManager._jobs) == 0
    assert len(JobManager._subscribers) == 0
