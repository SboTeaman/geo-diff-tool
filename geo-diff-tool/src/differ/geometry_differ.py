"""Geometry-level comparison logic."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
from shapely.geometry.base import BaseGeometry

from src.differ.matcher import FeatureMatcher
from src.differ.spatial_index import SpatialIndex
from src.logger import get_logger
from src.models import ChangeType, DiffResult, FeatureDiff, GeomDiffResult, MatchStrategy

log = get_logger(__name__)


class GeometryDiffer:
    """Compares individual geometries and full GeoDataFrame pairs."""

    def compare(
        self,
        geom1: BaseGeometry,
        geom2: BaseGeometry,
        tolerance: float = 0.001,
    ) -> GeomDiffResult:
        """Compute geometry-level diff metrics between geom1 and geom2."""
        sym_diff = geom1.symmetric_difference(geom2)
        sym_diff_area = sym_diff.area

        hausdorff = geom1.hausdorff_distance(geom2)
        area_delta = geom2.area - geom1.area

        if sym_diff_area <= tolerance:
            change = ChangeType.UNCHANGED
        else:
            change = ChangeType.MODIFIED

        return GeomDiffResult(
            change_type=change,
            area_delta=area_delta,
            hausdorff_distance=hausdorff,
            symmetric_difference_area=sym_diff_area,
        )

    def compare_datasets(
        self,
        gdf1: gpd.GeoDataFrame,
        gdf2: gpd.GeoDataFrame,
        matcher: FeatureMatcher,
        tolerance: float = 0.001,
        id_col: str = "id",
        strategy: MatchStrategy = MatchStrategy.ID,
    ) -> DiffResult:
        """Diff two GeoDataFrames and return a structured DiffResult.

        Builds an STRtree index over gdf2 so lookup is O(log n) per feature
        rather than a full scan.
        """
        if strategy == MatchStrategy.ID:
            id_mapping = matcher.match_by_id(gdf1, gdf2, id_col)
        elif strategy == MatchStrategy.SPATIAL:
            id_mapping = matcher.match_by_spatial(gdf1, gdf2, tolerance)
        else:
            id_mapping = matcher.match_by_attribute(gdf1, gdf2, id_col)

        index = SpatialIndex(gdf2)

        ids_v1: set[Any] = set(gdf1[id_col].dropna().tolist()) if id_col in gdf1.columns else set()
        ids_v2: set[Any] = set(gdf2[id_col].dropna().tolist()) if id_col in gdf2.columns else set()
        matched_v1 = set(id_mapping.keys())
        matched_v2 = set(id_mapping.values())

        added = list(ids_v2 - matched_v2)
        removed = list(ids_v1 - matched_v1)

        modified: list[FeatureDiff] = []
        unchanged: list[Any] = []

        v2_by_id: dict[Any, Any] = {}
        if id_col in gdf2.columns:
            for _, row in gdf2.iterrows():
                v2_by_id[row[id_col]] = row

        v1_by_id: dict[Any, Any] = {}
        if id_col in gdf1.columns:
            for _, row in gdf1.iterrows():
                v1_by_id[row[id_col]] = row

        for fid1, fid2 in id_mapping.items():
            row1 = v1_by_id.get(fid1)
            row2 = v2_by_id.get(fid2)

            if row1 is None or row2 is None:
                continue

            geom_diff = self.compare(row1.geometry, row2.geometry, tolerance)
            attr_changes = self._attribute_diff(row1, row2)

            if geom_diff.change_type == ChangeType.UNCHANGED and not attr_changes:
                unchanged.append(fid1)
            else:
                change = (
                    ChangeType.MODIFIED
                    if geom_diff.change_type == ChangeType.MODIFIED or attr_changes
                    else ChangeType.UNCHANGED
                )
                modified.append(
                    FeatureDiff(
                        feature_id=fid1,
                        change_type=change,
                        geometry_diff=geom_diff if geom_diff.change_type != ChangeType.UNCHANGED else None,
                        attribute_changes=attr_changes,
                    )
                )

        result = DiffResult(
            total_features_v1=len(gdf1),
            total_features_v2=len(gdf2),
            added=added,
            removed=removed,
            modified=modified,
            unchanged=unchanged,
            match_strategy=strategy,
        )

        log.info(
            "dataset_diff_complete",
            added=len(added),
            removed=len(removed),
            modified=len(modified),
            unchanged=len(unchanged),
        )
        return result

    def _attribute_diff(self, row1: Any, row2: Any) -> dict[str, tuple[Any, Any]]:
        """Return columns whose values differ between two GeoDataFrame rows."""
        changes: dict[str, tuple[Any, Any]] = {}
        skip = {"geometry"}

        common_cols = set(row1.index) & set(row2.index) - skip
        for col in common_cols:
            v1, v2 = row1[col], row2[col]
            # Treat NaN == NaN as equal to avoid spurious diffs
            both_null = _is_null(v1) and _is_null(v2)
            if not both_null and v1 != v2:
                changes[col] = (v1, v2)

        return changes


def _is_null(value: Any) -> bool:
    """Return True if value is None or a float NaN."""
    if value is None:
        return True
    try:
        import math

        return math.isnan(float(value))
    except (TypeError, ValueError):
        return False
