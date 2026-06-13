from pathlib import Path
import subprocess


class DownloadError(RuntimeError):
    pass


def download_url(url: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    template = str(output_dir / "%(id)s.%(ext)s")
    result = subprocess.run(
        ["yt-dlp", "--no-playlist", "-o", template, "--print", "after_move:filepath", url],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise DownloadError(result.stderr.strip() or "yt-dlp download failed")
    paths = [Path(line.strip()) for line in result.stdout.splitlines() if line.strip()]
    if not paths:
        raise DownloadError("yt-dlp did not report an output file")
    return paths[-1]
