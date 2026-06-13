from pathlib import Path
import sqlite3

from reels_kb.core import db
from reels_kb.core.models import JobType, SourceKind, Status


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None


class Repository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def init(self) -> None:
        db.initialize(self.db_path)

    def create_source(
        self,
        *,
        kind: SourceKind,
        uri: str,
        title: str | None,
        checksum: str | None = None,
        local_path: str | None = None,
    ) -> dict:
        with db.session(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO sources (kind, uri, title, checksum, local_path)
                VALUES (?, ?, ?, ?, ?)
                """,
                (kind.value, uri, title, checksum, local_path),
            )
            source = conn.execute(
                "SELECT * FROM sources WHERE kind = ? AND uri = ?",
                (kind.value, uri),
            ).fetchone()
            if source is None:
                source = conn.execute("SELECT * FROM sources WHERE checksum = ?", (checksum,)).fetchone()
            if source is None:
                raise RuntimeError("source insert failed")
            if source["status"] == Status.queued.value:
                self._create_job(conn, source["id"], JobType.ingest)
            return dict(source)

    def _create_job(self, conn: sqlite3.Connection, source_id: int, job_type: JobType) -> None:
        existing = conn.execute(
            "SELECT id FROM jobs WHERE source_id = ? AND type = ? AND status IN ('queued', 'running')",
            (source_id, job_type.value),
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO jobs (source_id, type) VALUES (?, ?)",
                (source_id, job_type.value),
            )

    def enqueue(self, source_id: int, job_type: JobType) -> None:
        with db.session(self.db_path) as conn:
            self._create_job(conn, source_id, job_type)

    def next_job(self) -> dict | None:
        with db.session(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT * FROM jobs
                WHERE status = 'queued'
                ORDER BY created_at, id
                LIMIT 1
                """
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                """
                UPDATE jobs
                SET status = 'running', attempts = attempts + 1, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (row["id"],),
            )
            return dict(conn.execute("SELECT * FROM jobs WHERE id = ?", (row["id"],)).fetchone())

    def complete_job(self, job_id: int) -> None:
        with db.session(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'succeeded', error = NULL, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (job_id,),
            )

    def fail_job(self, job_id: int, error: str) -> None:
        with db.session(self.db_path) as conn:
            job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if job is None:
                return
            next_status = "queued" if job["attempts"] < job["max_attempts"] else "failed"
            conn.execute(
                "UPDATE jobs SET status = ?, error = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (next_status, error[:1000], job_id),
            )
            if next_status == "failed":
                conn.execute(
                    "UPDATE sources SET status = 'needs_review', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (job["source_id"],),
                )

    def get_source(self, source_id: int) -> dict | None:
        with db.session(self.db_path) as conn:
            return row_to_dict(conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone())

    def list_sources(self) -> list[dict]:
        with db.session(self.db_path) as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM sources ORDER BY created_at DESC, id DESC")]

    def list_jobs(self) -> list[dict]:
        with db.session(self.db_path) as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM jobs ORDER BY created_at DESC, id DESC")]

    def update_source(self, source_id: int, **fields: str | None) -> None:
        if not fields:
            return
        names = ", ".join(f"{name} = ?" for name in fields)
        values = list(fields.values())
        with db.session(self.db_path) as conn:
            conn.execute(
                f"UPDATE sources SET {names}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (*values, source_id),
            )

    def add_artifact(self, source_id: int, fmt: str, path: Path) -> None:
        with db.session(self.db_path) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO transcript_artifacts (source_id, format, path) VALUES (?, ?, ?)",
                (source_id, fmt, str(path)),
            )

    def list_artifacts(self, source_id: int) -> list[dict]:
        with db.session(self.db_path) as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM transcript_artifacts WHERE source_id = ? ORDER BY format",
                    (source_id,),
                )
            ]

    def replace_chunks(self, source_id: int, chunks: list[str]) -> None:
        with db.session(self.db_path) as conn:
            conn.execute("DELETE FROM transcript_chunks_fts WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM transcript_chunks WHERE source_id = ?", (source_id,))
            for index, text in enumerate(chunks):
                cur = conn.execute(
                    """
                    INSERT INTO transcript_chunks (source_id, chunk_index, text)
                    VALUES (?, ?, ?)
                    """,
                    (source_id, index, text),
                )
                conn.execute(
                    "INSERT INTO transcript_chunks_fts (text, source_id, chunk_id) VALUES (?, ?, ?)",
                    (text, source_id, cur.lastrowid),
                )

    def search(self, query: str, limit: int = 20) -> list[dict]:
        with db.session(self.db_path) as conn:
            return [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT c.source_id, c.id AS chunk_id, c.chunk_index, s.title, c.text
                    FROM transcript_chunks_fts f
                    JOIN transcript_chunks c ON c.id = f.chunk_id
                    JOIN sources s ON s.id = c.source_id
                    WHERE transcript_chunks_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (query, limit),
                )
            ]

    def add_review(self, source_id: int, corrected_text: str) -> None:
        with db.session(self.db_path) as conn:
            conn.execute(
                "INSERT INTO reviews (source_id, corrected_text) VALUES (?, ?)",
                (source_id, corrected_text),
            )
            conn.execute(
                "UPDATE sources SET status = 'succeeded', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (source_id,),
            )

    def create_evaluation(self, name: str) -> dict:
        with db.session(self.db_path) as conn:
            completed = conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'succeeded'").fetchone()[0]
            failed = conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'failed'").fetchone()[0]
            chunks = conn.execute("SELECT COUNT(*) FROM transcript_chunks").fetchone()[0]
            cur = conn.execute(
                """
                INSERT INTO evaluation_runs (name, completed_jobs, failed_jobs, indexed_chunks)
                VALUES (?, ?, ?, ?)
                """,
                (name, completed, failed, chunks),
            )
            return dict(conn.execute("SELECT * FROM evaluation_runs WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_evaluations(self) -> list[dict]:
        with db.session(self.db_path) as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM evaluation_runs ORDER BY created_at DESC")]
