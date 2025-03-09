"""Performance benchmarks using pytest-benchmark."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from src.differ.geometry_differ import GeometryDiffer
from src.differ.matcher import FeatureMatcher
from src.differ.spatial_index import SpatialIndex


def _make_grid_gdf(n: int) -> gpd.GeoDataFrame:
    """Generate a grid of n²-ish square polygons for benchmarking."""
    import math

    side = math.ceil(math.sqrt(n))
    polys = []
    ids = []
    for i in range(side):
        for j in range(side):
            if len(polys) >= n:
                break
            x, y = float(i), float(j)
            polys.append(Polygon([(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x, y)]))
            ids.append(len(polys))
    return gpd.GeoDataFrame({"id": ids, "geometry": polys}, crs="EPSG:4326")


@pytest.fixture()
def gdf_100() -> gpd.GeoDataFrame:
    return _make_grid_gdf(100)


@pytest.fixture()
def gdf_1000() -> gpd.GeoDataFrame:
    return _make_grid_gdf(1000)


def test_bench_spatial_index_build(benchmark: pytest.FixtureRequest, gdf_100: gpd.GeoDataFrame) -> None:  # type: ignore[type-arg]
    benchmark(SpatialIndex, gdf_100)


def test_bench_spatial_index_nearest(benchmark: pytest.FixtureRequest, gdf_100: gpd.GeoDataFrame) -> None:  # type: ignore[type-arg]
    index = SpatialIndex(gdf_100)
    query_geom = Polygon([(5.5, 5.5), (6.5, 5.5), (6.5, 6.5), (5.5, 6.5), (5.5, 5.5)])
    benchmark(index.nearest, query_geom)


def test_bench_match_by_id(benchmark: pytest.FixtureRequest, gdf_100: gpd.GeoDataFrame) -> None:  # type: ignore[type-arg]
    matcher = FeatureMatcher()
    benchmark(matcher.match_by_id, gdf_100, gdf_100)


def test_bench_compare_datasets_100(benchmark: pytest.FixtureRequest, gdf_100: gpd.GeoDataFrame) -> None:  # type: ignore[type-arg]
    differ = GeometryDiffer()
    matcher = FeatureMatcher()
    benchmark(differ.compare_datasets, gdf_100, gdf_100, matcher)


def test_bench_compare_datasets_1000(
    benchmark: pytest.FixtureRequest, gdf_1000: gpd.GeoDataFrame  # type: ignore[type-arg]
) -> None:
    differ = GeometryDiffer()
    matcher = FeatureMatcher()
    benchmark(differ.compare_datasets, gdf_1000, gdf_1000, matcher)
