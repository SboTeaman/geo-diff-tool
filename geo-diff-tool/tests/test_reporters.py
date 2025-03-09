"""Tests for JSON, CSV, and HTML reporters."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import geopandas as gpd
import pytest

from src.differ.geometry_differ import GeometryDiffer
from src.differ.matcher import FeatureMatcher
from src.models import ChangeType, DiffResult, FeatureDiff, GeomDiffResult, MatchStrategy
from src.reporters.csv_reporter import CsvReporter
from src.reporters.html_reporter import HtmlReporter
from src.reporters.json_reporter import JsonReporter


@pytest.fixture()
def sample_diff(
    small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
) -> DiffResult:
    differ = GeometryDiffer()
    matcher = FeatureMatcher()
    return differ.compare_datasets(small_gdf_v1, small_gdf_v2, matcher)


class TestJsonReporter:
    def test_creates_file(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.json"
        JsonReporter().generate(sample_diff, out)
        assert out.exists()

    def test_valid_json(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.json"
        JsonReporter().generate(sample_diff, out)
        data = json.loads(out.read_text())
        assert "summary" in data

    def test_summary_keys(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.json"
        JsonReporter().generate(sample_diff, out)
        data = json.loads(out.read_text())
        for key in ("ADDED", "REMOVED", "MODIFIED", "UNCHANGED"):
            assert key in data["summary"]

    def test_added_list_present(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.json"
        JsonReporter().generate(sample_diff, out)
        data = json.loads(out.read_text())
        assert isinstance(data["added"], list)

    def test_modified_contains_geometry_diff(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.json"
        JsonReporter().generate(sample_diff, out)
        data = json.loads(out.read_text())
        for mod in data.get("modified", []):
            if "geometry_diff" in mod:
                assert "area_delta" in mod["geometry_diff"]


class TestCsvReporter:
    def test_creates_file(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.csv"
        CsvReporter().generate(sample_diff, out)
        assert out.exists()

    def test_has_header_row(self, tmp_path: Path, sample_diff: DiffResult) -> None:
        out = tmp_path / "report.csv"
        CsvReporter().generate(sample_diff, out)
        with out.open() as fh:
            reader = csv.DictReader(fh)
            assert "feature_id" in (reader.fieldnames or [])

    def test_row_count_matches_total_changes(
        self, tmp_path: Path, sample_diff: DiffResult
    ) -> None:
        out = tmp_path / "report.csv"
        CsvReporter().generate(sample_diff, out)
        with out.open() as fh:
            rows = list(csv.DictReader(fh))
        expected = (
            len(sample_diff.added)
            + len(sample_diff.removed)
            + len(sample_diff.modified)
            + len(sample_diff.unchanged)
        )
        assert len(rows) == expected


class TestHtmlReporter:
    def test_creates_file(
        self,
        tmp_path: Path,
        sample_diff: DiffResult,
        small_gdf_v1: gpd.GeoDataFrame,
        small_gdf_v2: gpd.GeoDataFrame,
    ) -> None:
        out = tmp_path / "report.html"
        reporter = HtmlReporter(gdf1=small_gdf_v1, gdf2=small_gdf_v2)
        reporter.generate(sample_diff, out)
        assert out.exists()

    def test_html_content_contains_leaflet(
        self,
        tmp_path: Path,
        sample_diff: DiffResult,
        small_gdf_v1: gpd.GeoDataFrame,
        small_gdf_v2: gpd.GeoDataFrame,
    ) -> None:
        out = tmp_path / "report.html"
        reporter = HtmlReporter(gdf1=small_gdf_v1, gdf2=small_gdf_v2)
        reporter.generate(sample_diff, out)
        content = out.read_text(encoding="utf-8")
        assert "leaflet" in content.lower()
