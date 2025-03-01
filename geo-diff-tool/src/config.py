"""Application-wide configuration and security helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Final

from src.exceptions import FileTooLargeError, PathTraversalError

MAX_FILE_SIZE_BYTES: Final[int] = 10 * 1024**3  # 10 GB
MAX_GEOMETRY_VERTICES: Final[int] = 100_000
DEFAULT_TOLERANCE: Final[float] = 0.001
DEFAULT_SLIVER_THRESHOLD: Final[float] = 1e-6

SUPPORTED_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {".geojson", ".json", ".gpkg", ".shp", ".fgb", ".parquet"}
)


def validate_input_path(user_input: str) -> Path:
    """Resolve and validate a user-supplied file path.

    Prevents path traversal and ensures the target exists.
    """
    path = Path(user_input)
    if ".." in path.parts:
        raise PathTraversalError("Path traversal not allowed")
    resolved = path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def check_file_size(path: Path) -> None:
    """Raise FileTooLargeError when path exceeds MAX_FILE_SIZE_BYTES."""
    if path.stat().st_size > MAX_FILE_SIZE_BYTES:
        raise FileTooLargeError(
            f"File {path.name} exceeds the {MAX_FILE_SIZE_BYTES // (1024**3)} GB limit"
        )


def check_extension(path: Path) -> None:
    """Raise UnsupportedFormatError for unrecognised file extensions."""
    from src.exceptions import UnsupportedFormatError

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFormatError(
            f"Extension {suffix!r} is not supported. "
            f"Supported: {sorted(SUPPORTED_EXTENSIONS)}"
        )
