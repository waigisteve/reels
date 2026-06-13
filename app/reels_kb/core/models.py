from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field


class SourceKind(StrEnum):
    url = "url"
    file = "file"


class JobType(StrEnum):
    ingest = "ingest"
    transcribe = "transcribe"
    index = "index"
    evaluate = "evaluate"


class Status(StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"
    needs_review = "needs_review"


class UrlCreate(BaseModel):
    url: str = Field(min_length=1)
    title: str | None = None


class FileCreate(BaseModel):
    path: Path
    title: str | None = None


class ReviewCreate(BaseModel):
    corrected_text: str = Field(min_length=1)


class SourceRead(BaseModel):
    id: int
    kind: SourceKind
    uri: str
    title: str | None
    checksum: str | None
    local_path: str | None
    status: Status
    created_at: str
    updated_at: str


class JobRead(BaseModel):
    id: int
    source_id: int
    type: JobType
    status: Status
    attempts: int
    max_attempts: int
    error: str | None
    created_at: str
    updated_at: str


class SearchResult(BaseModel):
    source_id: int
    chunk_id: int
    chunk_index: int
    title: str | None
    text: str


class EvaluationRead(BaseModel):
    id: int
    name: str
    completed_jobs: int
    failed_jobs: int
    indexed_chunks: int
    created_at: str
