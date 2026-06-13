from pathlib import Path

from reels_kb.core.config import get_settings
from reels_kb.services.exporter import export_transcript_artifacts


def test_export_transcript_artifacts_copies_to_managed_and_legacy_dirs(
    tmp_path: Path,
    monkeypatch,
) -> None:
    artifact_dir = tmp_path / "artifacts"
    artifact_dir.mkdir()
    transcript = artifact_dir / "hash.txt"
    subtitle = artifact_dir / "hash.srt"
    transcript.write_text("hello world", encoding="utf-8")
    subtitle.write_text("1\n00:00:00,000 --> 00:00:01,000\nhello", encoding="utf-8")
    monkeypatch.setenv("REELS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("REELS_LEGACY_TRANSCRIPTS_DIR", str(tmp_path / "legacy"))
    get_settings.cache_clear()
    settings = get_settings()

    exported = export_transcript_artifacts(
        settings,
        {"id": 7, "kind": "file", "uri": "/mnt/d/reels/topic.avi (System sounds).wav"},
        [transcript, subtitle],
    )

    assert settings.export_dir / "topic.avi (System sounds).txt" in exported
    assert settings.legacy_transcripts_dir / "topic.avi (System sounds).srt" in exported
    assert (settings.legacy_transcripts_dir / "topic.avi (System sounds).txt").read_text(
        encoding="utf-8"
    ) == "hello world"
