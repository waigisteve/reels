from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REELS_", env_file=".env", extra="ignore")

    data_dir: Path = Field(default=Path("./data"))
    database_path: Path | None = None
    whisper_bin: str = "whisper"
    whisper_model: str = "small"
    worker_sleep_seconds: float = 5.0
    max_retries: int = 2
    enable_url_downloads: bool = True
    enable_watch_scan: bool = True
    watch_dir: Path = Field(default=Path("/mnt/d/reels"))
    legacy_transcripts_dir: Path = Field(default=Path("/mnt/d/reels/transcripts"))
    export_legacy_transcripts: bool = True

    @property
    def db_path(self) -> Path:
        return self.database_path or self.data_dir / "reels.db"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def artifact_dir(self) -> Path:
        return self.data_dir / "artifacts"

    @property
    def export_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def failed_dir(self) -> Path:
        return self.data_dir / "failed"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    for directory in (
        settings.data_dir,
        settings.raw_dir,
        settings.artifact_dir,
        settings.export_dir,
        settings.failed_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    if settings.export_legacy_transcripts:
        settings.legacy_transcripts_dir.mkdir(parents=True, exist_ok=True)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
