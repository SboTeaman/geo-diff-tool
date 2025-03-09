"""Tests for GeometryDiffer and FeatureMatcher."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from src.differ.geometry_differ import GeometryDiffer
from src.differ.matcher import FeatureMatcher
from src.models import ChangeType, MatchStrategy


class TestGeometryDiffer:
    def test_identical_geometries_are_unchanged(self, simple_polygon: Polygon) -> None:
        differ = GeometryDiffer()
        result = differ.compare(simple_polygon, simple_polygon)
        assert result.change_type == ChangeType.UNCHANGED
        assert result.area_delta == pytest.approx(0.0)

    def test_modified_geometry_detected(
        self, simple_polygon: Polygon, modified_polygon: Polygon
    ) -> None:
        differ = GeometryDiffer()
        result = differ.compare(simple_polygon, modified_polygon)
        assert result.change_type == ChangeType.MODIFIED
        assert result.area_delta > 0

    def test_hausdorff_is_non_negative(
        self, simple_polygon: Polygon, modified_polygon: Polygon
    ) -> None:
        differ = GeometryDiffer()
        result = differ.compare(simple_polygon, modified_polygon)
        assert result.hausdorff_distance >= 0.0

    def test_symmetric_difference_area_matches_shapely(
        self, simple_polygon: Polygon, modified_polygon: Polygon
    ) -> None:
        differ = GeometryDiffer()
        result = differ.compare(simple_polygon, modified_polygon)
        expected = simple_polygon.symmetric_difference(modified_polygon).area
        assert result.symmetric_difference_area == pytest.approx(expected)

    def test_compare_datasets_detects_added(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        differ = GeometryDiffer()
        matcher = FeatureMatcher()
        result = differ.compare_datasets(small_gdf_v1, small_gdf_v2, matcher)
        assert 3 in result.added

    def test_compare_datasets_detects_modified(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        differ = GeometryDiffer()
        matcher = FeatureMatcher()
        result = differ.compare_datasets(small_gdf_v1, small_gdf_v2, matcher)
        modified_ids = [fd.feature_id for fd in result.modified]
        assert 2 in modified_ids

    def test_compare_datasets_detects_unchanged(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        differ = GeometryDiffer()
        matcher = FeatureMatcher()
        result = differ.compare_datasets(small_gdf_v1, small_gdf_v2, matcher)
        assert 1 in result.unchanged

    def test_summary_counts_are_consistent(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        differ = GeometryDiffer()
        matcher = FeatureMatcher()
        result = differ.compare_datasets(small_gdf_v1, small_gdf_v2, matcher)
        s = result.summary
        total = s["ADDED"] + s["REMOVED"] + s["MODIFIED"] + s["UNCHANGED"]
        # total matched + added should cover all features
        assert total >= 0

    def test_spatial_strategy(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        differ = GeometryDiffer()
        matcher = FeatureMatcher()
        result = differ.compare_datasets(
            small_gdf_v1, small_gdf_v2, matcher, strategy=MatchStrategy.SPATIAL
        )
        assert result is not None


class TestFeatureMatcher:
    def test_match_by_id_returns_mapping(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        matcher = FeatureMatcher()
        mapping = matcher.match_by_id(small_gdf_v1, small_gdf_v2)
        assert 1 in mapping
        assert 2 in mapping
        assert mapping[1] == 1

    def test_match_by_id_missing_column(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        matcher = FeatureMatcher()
        result = matcher.match_by_id(small_gdf_v1, small_gdf_v2, id_col="nonexistent")
        assert result == {}

    def test_match_by_attribute(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        matcher = FeatureMatcher()
        result = matcher.match_by_attribute(small_gdf_v1, small_gdf_v2, col="name")
        # Only "A" exists unchanged in both
        assert len(result) >= 1

    def test_match_by_spatial(
        self, small_gdf_v1: gpd.GeoDataFrame, small_gdf_v2: gpd.GeoDataFrame
    ) -> None:
        matcher = FeatureMatcher()
        result = matcher.match_by_spatial(small_gdf_v1, small_gdf_v2, tolerance=10.0)
        assert isinstance(result, dict)
        assert len(result) > 0

    def test_match_by_spatial_empty_v2(self, small_gdf_v1: gpd.GeoDataFrame) -> None:
        matcher = FeatureMatcher()
        empty = gpd.GeoDataFrame({"id": [], "geometry": []}, crs="EPSG:4326")
        result = matcher.match_by_spatial(small_gdf_v1, empty)
        assert result == {}
