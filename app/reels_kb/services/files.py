from pathlib import Path
import hashlib
import shutil


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_into_storage(source: Path, target_dir: Path, checksum: str) -> Path:
    suffix = source.suffix.lower()
    target = target_dir / f"{checksum}{suffix}"
    if not target.exists():
        shutil.copy2(source, target)
    return target
