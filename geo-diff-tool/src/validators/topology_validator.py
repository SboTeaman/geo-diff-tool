"""Topological consistency checks for GeoDataFrames."""

from __future__ import annotations

import geopandas as gpd
from shapely.geometry.base import BaseGeometry

from src.config import DEFAULT_SLIVER_THRESHOLD
from src.models import ValidationIssue


def validate_topology(
    gdf: gpd.GeoDataFrame,
    feature_id_col: str = "id",
    sliver_threshold: float = DEFAULT_SLIVER_THRESHOLD,
) -> list[ValidationIssue]:
    """Return topology-level ValidationIssues for a GeoDataFrame.

    Checks: duplicate geometries, sliver polygons, overlapping adjacency.
    """
    issues: list[ValidationIssue] = []

    issues.extend(_check_duplicate_geometries(gdf, feature_id_col))
    issues.extend(_check_slivers(gdf, feature_id_col, sliver_threshold))
    issues.extend(_check_overlaps(gdf, feature_id_col))

    return issues


def _get_id(row: gpd.GeoSeries, col: str) -> object:
    return row.get(col, row.name)


def _check_duplicate_geometries(
    gdf: gpd.GeoDataFrame,
    id_col: str,
) -> list[ValidationIssue]:
    """Flag features whose WKB representation appears more than once."""
    issues: list[ValidationIssue] = []
    seen: dict[bytes, object] = {}

    for _, row in gdf.iterrows():
        geom: BaseGeometry = row.geometry
        if geom is None or geom.is_empty:
            continue
        wkb = geom.wkb
        fid = _get_id(row, id_col)
        if wkb in seen:
            issues.append(
                ValidationIssue(
                    feature_id=fid,
                    type="DUPLICATE_GEOMETRY",
                    severity="WARNING",
                    message=f"Feature {fid} has identical geometry to {seen[wkb]}",
                )
            )
        else:
            seen[wkb] = fid

    return issues


def _check_slivers(
    gdf: gpd.GeoDataFrame,
    id_col: str,
    threshold: float,
) -> list[ValidationIssue]:
    """Flag polygon features whose area is below the sliver threshold."""
    issues: list[ValidationIssue] = []

    for _, row in gdf.iterrows():
        geom: BaseGeometry = row.geometry
        if geom is None or geom.is_empty:
            continue
        if geom.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        if geom.area < threshold:
            fid = _get_id(row, id_col)
            issues.append(
                ValidationIssue(
                    feature_id=fid,
                    type="SLIVER_POLYGON",
                    severity="WARNING",
                    message=f"Feature {fid} area {geom.area:.2e} < threshold {threshold}",
                )
            )

    return issues


def _check_overlaps(
    gdf: gpd.GeoDataFrame,
    id_col: str,
) -> list[ValidationIssue]:
    """Flag pairs of polygon features that overlap (not just touch)."""
    issues: list[ValidationIssue] = []

    if gdf.empty or len(gdf) < 2:
        return issues

    from shapely import STRtree

    geoms = gdf.geometry.values
    tree = STRtree(geoms)

    for i, geom in enumerate(geoms):
        if geom is None or geom.is_empty:
            continue
        candidates = tree.query(geom, predicate="overlaps")
        for j in candidates:
            if j <= i:
                # Avoid reporting the same pair twice
                continue
            fid_i = _get_id(gdf.iloc[i], id_col)
            fid_j = _get_id(gdf.iloc[j], id_col)
            issues.append(
                ValidationIssue(
                    feature_id=fid_i,
                    type="OVERLAP",
                    severity="WARNING",
                    message=f"Feature {fid_i} overlaps with {fid_j}",
                )
            )

    return issues
