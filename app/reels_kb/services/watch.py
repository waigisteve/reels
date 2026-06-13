from pathlib import Path

from reels_kb.core.config import Settings
from reels_kb.core.models import SourceKind
from reels_kb.core.repository import Repository
from reels_kb.services.files import sha256_file

SUPPORTED_SUFFIXES = {".mp3", ".m4a", ".mp4", ".mov", ".mkv", ".webm", ".avi", ".wav"}
TEMP_SUFFIXES = {".crdownload", ".part", ".tmp"}


def should_process_watch_file(path: Path, watch_dir: Path) -> bool:
    name = path.name
    suffix = path.suffix.lower()
    if not path.is_file():
        return False
    if suffix in TEMP_SUFFIXES:
        return False
    if suffix not in SUPPORTED_SUFFIXES:
        return False
    if "(Input audio)" in name:
        return False
    if suffix == ".wav" and "System sounds" not in name:
        return False
    if suffix == ".avi" and (watch_dir / f"{name} (System sounds).wav").exists():
        return False
    return True


def scan_watch_dir(repo: Repository, settings: Settings) -> int:
    if not settings.enable_watch_scan or not settings.watch_dir.exists():
        return 0

    created = 0
    for path in sorted(settings.watch_dir.iterdir()):
        if not should_process_watch_file(path, settings.watch_dir):
            continue
        checksum = sha256_file(path)
        before = len(repo.list_sources())
        repo.create_source(
            kind=SourceKind.file,
            uri=str(path),
            title=path.stem,
            checksum=checksum,
        )
        after = len(repo.list_sources())
        if after > before:
            created += 1
    return created
