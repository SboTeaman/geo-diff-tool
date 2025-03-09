"""Tests for geometry, attribute, and topology validators."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from src.exceptions import GeometryTooComplexError
from src.validators.attribute_validator import validate_attributes
from src.validators.geometry_validator import validate_geometry, validate_geometry_complexity
from src.validators.topology_validator import validate_topology


class TestGeometryValidator:
    def test_valid_polygon_returns_no_issues(self, simple_polygon: Polygon) -> None:
        issues = validate_geometry(simple_polygon, feature_id=1)
        assert issues == []

    def test_invalid_self_intersecting_polygon(self) -> None:
        # Bow-tie / figure-8 polygon — self-intersecting
        bowtie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
        issues = validate_geometry(bowtie, feature_id="bow")
        types = [i.type for i in issues]
        assert "SELF_INTERSECTION" in types

    def test_none_geometry_returns_error(self) -> None:
        issues = validate_geometry(None, feature_id=99)  # type: ignore[arg-type]
        assert any(i.severity == "ERROR" for i in issues)

    def test_complexity_check_passes_for_simple(self, simple_polygon: Polygon) -> None:
        validate_geometry_complexity(simple_polygon, feature_id=1, max_vertices=100_000)

    def test_complexity_check_raises_for_large(self) -> None:
        coords = [(float(i), float(i % 10)) for i in range(200_001)]
        coords.append(coords[0])
        large_poly = Polygon(coords)
        with pytest.raises(GeometryTooComplexError):
            validate_geometry_complexity(large_poly, feature_id=1, max_vertices=100_000)


class TestAttributeValidator:
    def test_valid_gdf_returns_no_issues(self, small_gdf_v1: gpd.GeoDataFrame) -> None:
        issues = validate_attributes(small_gdf_v1)
        # No errors expected on clean fixture
        errors = [i for i in issues if i.severity == "ERROR"]
        assert errors == []

    def test_duplicate_id_detected(self) -> None:
        gdf = gpd.GeoDataFrame(
            {
                "id": [1, 1, 2],
                "geometry": [
                    Polygon([(0, 0), (1, 0), (1, 1), (0, 0)]),
                    Polygon([(1, 1), (2, 1), (2, 2), (1, 1)]),
                    Polygon([(2, 2), (3, 2), (3, 3), (2, 2)]),
                ],
            },
            crs="EPSG:4326",
        )
        issues = validate_attributes(gdf)
        types = [i.type for i in issues]
        assert "DUPLICATE_ID" in types

    def test_high_null_ratio_warning(self) -> None:
        gdf = gpd.GeoDataFrame(
            {
                "id": [1, 2, 3],
                "sparse_col": [None, None, 1.0],
                "geometry": [
                    Polygon([(0, 0), (1, 0), (1, 1), (0, 0)]),
                    Polygon([(1, 1), (2, 1), (2, 2), (1, 1)]),
                    Polygon([(2, 2), (3, 2), (3, 3), (2, 2)]),
                ],
            },
            crs="EPSG:4326",
        )
        issues = validate_attributes(gdf)
        types = [i.type for i in issues]
        assert "HIGH_NULL_RATIO" in types


class TestTopologyValidator:
    def test_no_issues_for_clean_gdf(self, small_gdf_v1: gpd.GeoDataFrame) -> None:
        issues = validate_topology(small_gdf_v1)
        errors = [i for i in issues if i.severity == "ERROR"]
        assert errors == []

    def test_sliver_detection(self) -> None:
        sliver = Polygon([(0, 0), (0.000001, 0), (0.000001, 0.000001), (0, 0)])
        gdf = gpd.GeoDataFrame(
            {"id": [1], "geometry": [sliver]},
            crs="EPSG:4326",
        )
        issues = validate_topology(gdf, sliver_threshold=1e-3)
        types = [i.type for i in issues]
        assert "SLIVER_POLYGON" in types

    def test_duplicate_geometry_detection(self) -> None:
        poly = Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])
        gdf = gpd.GeoDataFrame(
            {"id": [1, 2], "geometry": [poly, poly]},
            crs="EPSG:4326",
        )
        issues = validate_topology(gdf)
        types = [i.type for i in issues]
        assert "DUPLICATE_GEOMETRY" in types
