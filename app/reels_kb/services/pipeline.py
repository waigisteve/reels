from pathlib import Path

from reels_kb.core.config import Settings
from reels_kb.core.models import JobType, SourceKind, Status
from reels_kb.core.repository import Repository
from reels_kb.services.chunking import chunk_text
from reels_kb.services.downloader import download_url
from reels_kb.services.exporter import export_transcript_artifacts
from reels_kb.services.files import copy_into_storage, sha256_file
from reels_kb.services.transcription import WhisperTranscriber


def ingest_source(repo: Repository, settings: Settings, source: dict) -> None:
    if source["kind"] == SourceKind.file.value:
        input_path = Path(source["uri"]).expanduser()
        if not input_path.exists():
            raise FileNotFoundError(f"source file does not exist: {input_path}")
        checksum = sha256_file(input_path)
        stored = copy_into_storage(input_path, settings.raw_dir, checksum)
    else:
        if not settings.enable_url_downloads:
            raise RuntimeError("URL downloads are disabled")
        downloaded = download_url(source["uri"], settings.raw_dir)
        checksum = sha256_file(downloaded)
        stored = downloaded.rename(settings.raw_dir / f"{checksum}{downloaded.suffix.lower()}")

    repo.update_source(
        source["id"],
        checksum=checksum,
        local_path=str(stored),
        status=Status.queued.value,
    )
    repo.enqueue(source["id"], JobType.transcribe)


def transcribe_source(repo: Repository, settings: Settings, source: dict) -> None:
    media_path = Path(source["local_path"] or "")
    if not media_path.exists():
        raise FileNotFoundError("source has no local media file")

    transcriber = WhisperTranscriber(settings.whisper_bin, settings.whisper_model, settings.artifact_dir)
    artifacts = transcriber.transcribe(source["id"], media_path)
    for artifact in artifacts:
        repo.add_artifact(source["id"], artifact.suffix.lstrip(".") or "unknown", artifact)
    export_transcript_artifacts(settings, source, artifacts)
    repo.enqueue(source["id"], JobType.index)


def index_source(repo: Repository, source: dict) -> None:
    artifacts = repo.list_artifacts(source["id"])
    txt_artifact = next((item for item in artifacts if item["format"] == "txt"), None)
    if txt_artifact is None:
        raise FileNotFoundError("transcription did not produce a txt artifact")
    text = Path(txt_artifact["path"]).read_text(encoding="utf-8", errors="replace")
    chunks = chunk_text(text)
    repo.replace_chunks(source["id"], chunks)
    repo.update_source(source["id"], status=Status.succeeded.value)


def process_job(repo: Repository, settings: Settings, job: dict) -> None:
    source = repo.get_source(job["source_id"])
    if source is None:
        raise RuntimeError(f"source not found: {job['source_id']}")

    if job["type"] == JobType.ingest.value:
        ingest_source(repo, settings, source)
    elif job["type"] == JobType.transcribe.value:
        transcribe_source(repo, settings, source)
    elif job["type"] == JobType.index.value:
        index_source(repo, source)
    elif job["type"] == JobType.evaluate.value:
        repo.create_evaluation(f"source-{source['id']}")
    else:
        raise RuntimeError(f"unknown job type: {job['type']}")
