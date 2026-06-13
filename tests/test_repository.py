from pathlib import Path

from reels_kb.core.models import JobType, SourceKind
from reels_kb.core.repository import Repository


def test_create_source_queues_ingest_job(tmp_path: Path) -> None:
    repo = Repository(tmp_path / "test.db")
    repo.init()

    source = repo.create_source(kind=SourceKind.file, uri="/tmp/video.mp4", title="Video")
    jobs = repo.list_jobs()

    assert source["title"] == "Video"
    assert len(jobs) == 1
    assert jobs[0]["type"] == JobType.ingest.value


def test_search_returns_indexed_chunks(tmp_path: Path) -> None:
    repo = Repository(tmp_path / "test.db")
    repo.init()
    source = repo.create_source(kind=SourceKind.file, uri="/tmp/video.mp4", title="Scaling")
    repo.replace_chunks(source["id"], ["database sharding basics", "queue workers and retries"])

    results = repo.search("sharding")

    assert len(results) == 1
    assert results[0]["title"] == "Scaling"
    assert results[0]["text"] == "database sharding basics"


def test_failed_job_requeues_until_attempts_exhausted(tmp_path: Path) -> None:
    repo = Repository(tmp_path / "test.db")
    repo.init()
    repo.create_source(kind=SourceKind.file, uri="/missing.mp4", title=None)

    first = repo.next_job()
    assert first is not None
    repo.fail_job(first["id"], "missing")
    assert repo.list_jobs()[0]["status"] == "queued"

    second = repo.next_job()
    assert second is not None
    repo.fail_job(second["id"], "missing")
    assert repo.list_jobs()[0]["status"] == "failed"
