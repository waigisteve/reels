# V2 Architecture

V2 converts the original local Bash automation into a containerized local platform.

## Components

- `api`: FastAPI service that owns source submission, job visibility, search, reviews, and evaluations.
- `worker`: background worker that processes queued jobs from SQLite.
- `sqlite`: file-backed metadata store at `REELS_DATA_DIR/reels.db`.
- `storage`: host-mounted directories for raw media and generated transcript artifacts.
- `ui`: minimal server-rendered operator interface exposed by the API container.

## Data Flow

1. A URL or local file path is submitted to the API.
2. A `Source` row is created and an `ingest` job is queued.
3. The worker downloads or copies the media into managed raw storage.
4. A `transcribe` job runs Whisper and stores all transcript artifacts.
5. An `index` job chunks the text transcript and writes SQLite FTS rows.
6. Search queries read from the chunk index.
7. Failed jobs are retried and eventually leave the source in `needs_review`.

## Production Readiness Still Needed

- Authentication and role separation
- Browser-based screen capture agent
- Postgres migration and external object storage
- Semantic embedding backend and vector index
- Queue service for distributed workers
- More complete evaluation metrics with reference transcripts
