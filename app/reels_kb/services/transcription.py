from pathlib import Path
import subprocess


class TranscriptionError(RuntimeError):
    pass


class WhisperTranscriber:
    def __init__(self, whisper_bin: str, model: str, artifact_dir: Path) -> None:
        self.whisper_bin = whisper_bin
        self.model = model
        self.artifact_dir = artifact_dir

    def transcribe(self, source_id: int, media_path: Path) -> list[Path]:
        output_dir = self.artifact_dir / str(source_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [
                self.whisper_bin,
                str(media_path),
                "--model",
                self.model,
                "--task",
                "transcribe",
                "--output_format",
                "all",
                "--output_dir",
                str(output_dir),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise TranscriptionError(result.stderr.strip() or "Whisper transcription failed")
        return sorted(path for path in output_dir.iterdir() if path.is_file())
