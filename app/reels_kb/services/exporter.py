from pathlib import Path
import re
import shutil

from reels_kb.core.config import Settings


def transcript_stem(source: dict) -> str:
    if source.get("kind") == "file":
        return Path(source["uri"]).stem
    if source.get("title"):
        return safe_filename(source["title"])
    return f"source-{source['id']}"


def safe_filename(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value).strip()
    return cleaned or "untitled"


def export_transcript_artifacts(settings: Settings, source: dict, artifacts: list[Path]) -> list[Path]:
    exported: list[Path] = []
    targets = [settings.export_dir]
    if settings.export_legacy_transcripts:
        targets.append(settings.legacy_transcripts_dir)

    stem = transcript_stem(source)
    for target_dir in targets:
        target_dir.mkdir(parents=True, exist_ok=True)
        for artifact in artifacts:
            if not artifact.is_file():
                continue
            target = target_dir / f"{stem}{artifact.suffix}"
            shutil.copy2(artifact, target)
            exported.append(target)
    return exported
