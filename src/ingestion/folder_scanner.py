"""Local-filesystem folder scanning for the "point at a project folder"
document ingestion path.

Local-only by design: this reads files directly off disk via pathlib, so
it only works while the app runs on the same machine as the browser. It
will not work once this app is deployed to a remote server (e.g.
Streamlit Community Cloud), which has no access to the user's local
filesystem - that tradeoff was made deliberately, not an oversight.
"""

from pathlib import Path

from pydantic import BaseModel

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
EXCLUDED_DIR_NAMES = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    "dist", "build", ".idea", ".vscode",
}
MAX_DEPTH = 4
MAX_FILES = 50
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


class ScannedFile(BaseModel):
    filename: str  # basename, e.g. "charter.pdf"
    relative_path: str  # e.g. "subdir/charter.pdf" - classifier hint + summary label
    content: bytes


class FolderScanResult(BaseModel):
    files: list[ScannedFile]
    skipped: list[tuple[str, str]]  # (relative_path, reason)


class FolderScanError(ValueError):
    pass


def _iter_candidate_paths(root: Path, max_depth: int):
    """Yields files under root with a supported extension, skipping
    excluded directory names, bounded to max_depth levels of nesting."""

    def _walk(directory: Path, depth: int):
        if depth > max_depth:
            return
        try:
            entries = sorted(directory.iterdir())
        except PermissionError:
            return
        for entry in entries:
            if entry.is_dir():
                if entry.name in EXCLUDED_DIR_NAMES or entry.name.startswith("."):
                    continue
                yield from _walk(entry, depth + 1)
            elif entry.is_file() and entry.suffix.lower() in SUPPORTED_EXTENSIONS:
                yield entry

    yield from _walk(root, 0)


def scan_folder(folder_path: str) -> FolderScanResult:
    root = Path(folder_path).expanduser()

    if not root.exists():
        raise FolderScanError(f"Folder not found: {folder_path}")
    if not root.is_dir():
        raise FolderScanError(f"Not a directory: {folder_path}")

    files: list[ScannedFile] = []
    skipped: list[tuple[str, str]] = []

    for path in _iter_candidate_paths(root, MAX_DEPTH):
        relative_path = str(path.relative_to(root))
        try:
            size = path.stat().st_size
        except OSError as e:
            skipped.append((relative_path, f"couldn't stat file: {e}"))
            continue

        if size > MAX_FILE_SIZE_BYTES:
            skipped.append((relative_path, f"file too large ({size / 1024 / 1024:.1f} MB > 20 MB limit)"))
            continue

        if len(files) >= MAX_FILES:
            raise FolderScanError(
                f"Found more than {MAX_FILES} matching files under {folder_path} - "
                "point at a narrower folder containing just your program documents."
            )

        try:
            content = path.read_bytes()
        except PermissionError:
            skipped.append((relative_path, "permission denied"))
            continue
        except OSError as e:
            skipped.append((relative_path, f"couldn't read file: {e}"))
            continue

        files.append(ScannedFile(filename=path.name, relative_path=relative_path, content=content))

    return FolderScanResult(files=files, skipped=skipped)
