"""Shared pytest fixtures for geo-diff-tool tests."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture()
def sample_v1_path() -> Path:
    """Absolute path to the v1 GeoJSON fixture."""
    return FIXTURES_DIR / "sample_v1.geojson"


@pytest.fixture()
def sample_v2_path() -> Path:
    """Absolute path to the v2 GeoJSON fixture."""
    return FIXTURES_DIR / "sample_v2.geojson"


@pytest.fixture()
def sample_v1(sample_v1_path: Path) -> gpd.GeoDataFrame:
    """GeoDataFrame loaded from sample_v1.geojson."""
    return gpd.read_file(sample_v1_path)


@pytest.fixture()
def sample_v2(sample_v2_path: Path) -> gpd.GeoDataFrame:
    """GeoDataFrame loaded from sample_v2.geojson."""
    return gpd.read_file(sample_v2_path)


@pytest.fixture()
def simple_polygon() -> Polygon:
    """A straightforward rectangular polygon."""
    return Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])


@pytest.fixture()
def modified_polygon() -> Polygon:
    """Rectangle with one corner shifted — used to test geometry diffs."""
    return Polygon([(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2), (0, 0)])


@pytest.fixture()
def small_gdf_v1() -> gpd.GeoDataFrame:
    """Minimal two-feature GeoDataFrame for unit testing."""
    return gpd.GeoDataFrame(
        {
            "id": [1, 2],
            "name": ["A", "B"],
            "value": [10.0, 20.0],
            "geometry": [
                Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]),
                Polygon([(2, 0), (3, 0), (3, 1), (2, 1), (2, 0)]),
            ],
        },
        crs="EPSG:4326",
    )


@pytest.fixture()
def small_gdf_v2() -> gpd.GeoDataFrame:
    """v2 with one modified feature and one added feature."""
    return gpd.GeoDataFrame(
        {
            "id": [1, 2, 3],
            "name": ["A", "B_changed", "C"],
            "value": [10.0, 25.0, 30.0],
            "geometry": [
                Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]),
                Polygon([(2, 0), (3.5, 0), (3.5, 1.5), (2, 1.5), (2, 0)]),
                Polygon([(4, 0), (5, 0), (5, 1), (4, 1), (4, 0)]),
            ],
        },
        crs="EPSG:4326",
    )
