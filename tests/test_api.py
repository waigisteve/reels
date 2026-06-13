from pathlib import Path

from reels_kb.api.app import create_app
from reels_kb.core.config import get_settings
from reels_kb.core.models import SourceKind
from reels_kb.core.repository import Repository
from reels_kb.services.files import sha256_file


def test_api_registers_expected_routes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("REELS_DATA_DIR", str(tmp_path / "data"))
    get_settings.cache_clear()

    app = create_app()
    routes = {(route.path, next(iter(route.methods))) for route in app.routes if hasattr(route, "methods")}

    assert ("/sources/file", "POST") in routes
    assert ("/sources/url", "POST") in routes
    assert ("/search", "GET") in routes
    assert ("/evaluations/run", "POST") in routes


def test_file_intake_contract_creates_source_and_ingest_job(tmp_path: Path) -> None:
    media = tmp_path / "sample.mp4"
    media.write_bytes(b"fake media")
    repo = Repository(tmp_path / "test.db")
    repo.init()

    source = repo.create_source(
        kind=SourceKind.file,
        uri=str(media),
        title="Sample",
        checksum=sha256_file(media),
    )

    assert source["title"] == "Sample"
    assert repo.list_jobs()[0]["type"] == "ingest"
