"""Integration tests for the Click CLI commands."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from src.cli import geo_diff


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


class TestCompareCli:
    def test_compare_produces_json(
        self,
        runner: CliRunner,
        sample_v1_path: Path,
        sample_v2_path: Path,
        tmp_path: Path,
    ) -> None:
        out = tmp_path / "out.json"
        result = runner.invoke(
            geo_diff,
            ["compare", str(sample_v1_path), str(sample_v2_path), "--output", str(out)],
        )
        assert result.exit_code == 0, result.output
        assert out.exists()

    def test_compare_csv_format(
        self,
        runner: CliRunner,
        sample_v1_path: Path,
        sample_v2_path: Path,
        tmp_path: Path,
    ) -> None:
        out = tmp_path / "out.csv"
        result = runner.invoke(
            geo_diff,
            [
                "compare",
                str(sample_v1_path),
                str(sample_v2_path),
                "--output",
                str(out),
                "--format",
                "csv",
            ],
        )
        assert result.exit_code == 0, result.output
        assert out.exists()

    def test_compare_invalid_path_exits_nonzero(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        result = runner.invoke(
            geo_diff,
            ["compare", "/nonexistent/file.geojson", "/also/missing.geojson"],
        )
        assert result.exit_code != 0

    def test_compare_help(self, runner: CliRunner) -> None:
        result = runner.invoke(geo_diff, ["compare", "--help"])
        assert result.exit_code == 0
        assert "Compare" in result.output


class TestValidateCli:
    def test_validate_clean_file_exits_zero(
        self, runner: CliRunner, sample_v1_path: Path
    ) -> None:
        result = runner.invoke(geo_diff, ["validate", str(sample_v1_path)])
        assert result.exit_code == 0, result.output

    def test_validate_help(self, runner: CliRunner) -> None:
        result = runner.invoke(geo_diff, ["validate", "--help"])
        assert result.exit_code == 0

    def test_validate_output_file(
        self, runner: CliRunner, sample_v1_path: Path, tmp_path: Path
    ) -> None:
        out = tmp_path / "validation.json"
        result = runner.invoke(
            geo_diff, ["validate", str(sample_v1_path), "--output", str(out)]
        )
        assert result.exit_code == 0
        assert out.exists()


class TestStatsCli:
    def test_stats_outputs_json(
        self, runner: CliRunner, sample_v1_path: Path
    ) -> None:
        result = runner.invoke(geo_diff, ["stats", str(sample_v1_path)])
        assert result.exit_code == 0
        assert "feature_count" in result.output

    def test_stats_help(self, runner: CliRunner) -> None:
        result = runner.invoke(geo_diff, ["stats", "--help"])
        assert result.exit_code == 0


class TestMergeReportsCli:
    def test_merge_two_reports(
        self,
        runner: CliRunner,
        sample_v1_path: Path,
        sample_v2_path: Path,
        tmp_path: Path,
    ) -> None:
        # First produce two JSON reports
        r1 = tmp_path / "r1.json"
        r2 = tmp_path / "r2.json"
        runner.invoke(
            geo_diff,
            ["compare", str(sample_v1_path), str(sample_v2_path), "--output", str(r1)],
        )
        runner.invoke(
            geo_diff,
            ["compare", str(sample_v1_path), str(sample_v2_path), "--output", str(r2)],
        )

        out = tmp_path / "merged.json"
        result = runner.invoke(
            geo_diff, ["merge-reports", str(r1), str(r2), "--output", str(out)]
        )
        assert result.exit_code == 0, result.output
        assert out.exists()

    def test_merge_help(self, runner: CliRunner) -> None:
        result = runner.invoke(geo_diff, ["merge-reports", "--help"])
        assert result.exit_code == 0
