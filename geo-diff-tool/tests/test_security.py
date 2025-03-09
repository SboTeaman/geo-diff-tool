"""Security-focused tests: path traversal, file size, extension checks."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.config import check_extension, check_file_size, validate_input_path
from src.exceptions import FileTooLargeError, PathTraversalError, UnsupportedFormatError


class TestPathValidation:
    def test_path_traversal_raises(self) -> None:
        with pytest.raises(PathTraversalError):
            validate_input_path("../../etc/passwd")

    def test_path_traversal_in_middle_raises(self) -> None:
        with pytest.raises(PathTraversalError):
            validate_input_path("some/dir/../../../etc/secret")

    def test_nonexistent_file_raises_file_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            validate_input_path(str(tmp_path / "does_not_exist.geojson"))

    def test_valid_path_returns_resolved_path(self, tmp_path: Path) -> None:
        f = tmp_path / "valid.geojson"
        f.write_text("{}", encoding="utf-8")
        result = validate_input_path(str(f))
        assert result == f.resolve()

    def test_path_without_traversal_is_accepted(
        self, sample_v1_path: Path
    ) -> None:
        result = validate_input_path(str(sample_v1_path))
        assert result.exists()


class TestFileSizeCheck:
    def test_file_within_limit_passes(self, tmp_path: Path) -> None:
        small = tmp_path / "small.geojson"
        small.write_bytes(b"x" * 100)
        check_file_size(small)  # should not raise

    def test_file_exceeding_limit_raises(self, tmp_path: Path) -> None:
        large = tmp_path / "large.geojson"
        large.write_bytes(b"x" * 100)
        with patch("src.config.MAX_FILE_SIZE_BYTES", 10):
            with pytest.raises(FileTooLargeError):
                check_file_size(large)


class TestExtensionCheck:
    def test_geojson_is_supported(self, tmp_path: Path) -> None:
        f = tmp_path / "file.geojson"
        check_extension(f)  # should not raise

    def test_gpkg_is_supported(self, tmp_path: Path) -> None:
        f = tmp_path / "file.gpkg"
        check_extension(f)

    def test_txt_is_not_supported(self, tmp_path: Path) -> None:
        f = tmp_path / "file.txt"
        with pytest.raises(UnsupportedFormatError):
            check_extension(f)

    def test_exe_is_not_supported(self, tmp_path: Path) -> None:
        f = tmp_path / "malicious.exe"
        with pytest.raises(UnsupportedFormatError):
            check_extension(f)

    def test_extension_check_is_case_insensitive(self, tmp_path: Path) -> None:
        f = tmp_path / "FILE.GEOJSON"
        check_extension(f)  # should not raise
