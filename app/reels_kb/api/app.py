from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from reels_kb.core.config import get_settings
from reels_kb.core.models import (
    EvaluationRead,
    FileCreate,
    JobRead,
    ReviewCreate,
    SearchResult,
    SourceKind,
    SourceRead,
    UrlCreate,
)
from reels_kb.core.repository import Repository
from reels_kb.services.files import sha256_file


def create_app() -> FastAPI:
    settings = get_settings()
    repo = Repository(settings.db_path)
    repo.init()

    app = FastAPI(title="Reels Knowledge Base", version="0.2.0")
    package_dir = Path(__file__).resolve().parents[1]
    templates = Jinja2Templates(directory=str(package_dir / "templates"))
    app.mount("/static", StaticFiles(directory=str(package_dir / "static")), name="static")

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "sources": repo.list_sources(),
                "jobs": repo.list_jobs()[:10],
            },
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/sources/url", response_model=SourceRead)
    def create_url(payload: UrlCreate) -> dict:
        return repo.create_source(kind=SourceKind.url, uri=payload.url, title=payload.title)

    @app.post("/sources/file", response_model=SourceRead)
    def create_file(payload: FileCreate) -> dict:
        path = payload.path.expanduser()
        if not path.exists():
            raise HTTPException(status_code=404, detail="file does not exist")
        checksum = sha256_file(path)
        return repo.create_source(
            kind=SourceKind.file,
            uri=str(path),
            title=payload.title or path.stem,
            checksum=checksum,
        )

    @app.get("/sources", response_model=list[SourceRead])
    def list_sources() -> list[dict]:
        return repo.list_sources()

    @app.get("/sources/{source_id}", response_model=SourceRead)
    def get_source(source_id: int) -> dict:
        source = repo.get_source(source_id)
        if source is None:
            raise HTTPException(status_code=404, detail="source not found")
        return source

    @app.get("/jobs", response_model=list[JobRead])
    def list_jobs() -> list[dict]:
        return repo.list_jobs()

    @app.get("/transcripts/{source_id}")
    def get_transcripts(source_id: int) -> dict:
        source = repo.get_source(source_id)
        if source is None:
            raise HTTPException(status_code=404, detail="source not found")
        return {"source": source, "artifacts": repo.list_artifacts(source_id)}

    @app.get("/search", response_model=list[SearchResult])
    def search(q: str, limit: int = 20) -> list[dict]:
        return repo.search(q, limit)

    @app.post("/reviews/{source_id}")
    def create_review(source_id: int, payload: ReviewCreate) -> dict[str, str]:
        if repo.get_source(source_id) is None:
            raise HTTPException(status_code=404, detail="source not found")
        repo.add_review(source_id, payload.corrected_text)
        return {"status": "ok"}

    @app.get("/evaluations", response_model=list[EvaluationRead])
    def list_evaluations() -> list[dict]:
        return repo.list_evaluations()

    @app.post("/evaluations/run", response_model=EvaluationRead)
    def run_evaluation(name: str = "manual") -> dict:
        return repo.create_evaluation(name)

    return app
