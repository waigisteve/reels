from pathlib import Path

from reels_kb.core.config import get_settings
from reels_kb.core.repository import Repository
from reels_kb.services.watch import scan_watch_dir, should_process_watch_file


def test_watch_filter_matches_legacy_rules(tmp_path: Path) -> None:
    watch_dir = tmp_path
    avi = watch_dir / "topic.avi"
    wav = watch_dir / "topic.avi (System sounds).wav"
    mic = watch_dir / "topic.avi (Input audio).wav"
    plain_wav = watch_dir / "plain.wav"
    temp = watch_dir / "download.part"
    for path in (avi, wav, mic, plain_wav, temp):
        path.write_bytes(b"media")

    assert should_process_watch_file(wav, watch_dir) is True
    assert should_process_watch_file(avi, watch_dir) is False
    assert should_process_watch_file(mic, watch_dir) is False
    assert should_process_watch_file(plain_wav, watch_dir) is False
    assert should_process_watch_file(temp, watch_dir) is False


def test_scan_watch_dir_creates_file_source(tmp_path: Path, monkeypatch) -> None:
    watch_dir = tmp_path / "watch"
    watch_dir.mkdir()
    media = watch_dir / "lesson.avi (System sounds).wav"
    media.write_bytes(b"media")
    data_dir = tmp_path / "data"
    monkeypatch.setenv("REELS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("REELS_WATCH_DIR", str(watch_dir))
    monkeypatch.setenv("REELS_LEGACY_TRANSCRIPTS_DIR", str(tmp_path / "transcripts"))
    get_settings.cache_clear()
    settings = get_settings()
    repo = Repository(settings.db_path)
    repo.init()

    assert scan_watch_dir(repo, settings) == 1
    assert scan_watch_dir(repo, settings) == 0

    sources = repo.list_sources()
    jobs = repo.list_jobs()
    assert sources[0]["uri"] == str(media)
    assert sources[0]["title"] == "lesson.avi (System sounds)"
    assert jobs[0]["type"] == "ingest"
