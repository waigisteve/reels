import time

from reels_kb.core.config import get_settings
from reels_kb.core.repository import Repository
from reels_kb.services.pipeline import process_job
from reels_kb.services.watch import scan_watch_dir


def run_once(repo: Repository | None = None) -> bool:
    settings = get_settings()
    repo = repo or Repository(settings.db_path)
    repo.init()
    job = repo.next_job()
    if job is None:
        return scan_watch_dir(repo, settings) > 0
    try:
        process_job(repo, settings, job)
        repo.complete_job(job["id"])
    except Exception as exc:
        repo.fail_job(job["id"], str(exc))
    return True


def run_worker() -> None:
    settings = get_settings()
    repo = Repository(settings.db_path)
    repo.init()
    while True:
        did_work = run_once(repo)
        if not did_work:
            time.sleep(settings.worker_sleep_seconds)


if __name__ == "__main__":
    run_worker()
