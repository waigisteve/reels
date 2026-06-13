from pathlib import Path

from reels_kb.core.config import get_settings
from reels_kb.core.models import SourceKind
from reels_kb.core.repository import Repository
from reels_kb.worker import run_once


def test_worker_marks_missing_file_job_for_retry(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("REELS_DATA_DIR", str(tmp_path / "data"))
    get_settings.cache_clear()
    repo = Repository(get_settings().db_path)
    repo.init()
    repo.create_source(kind=SourceKind.file, uri=str(tmp_path / "missing.mp4"), title=None)

    assert run_once(repo) is True

    jobs = repo.list_jobs()
    assert jobs[0]["status"] == "queued"
    assert jobs[0]["attempts"] == 1
