"""Feature matching strategies between two GeoDataFrames."""

from __future__ import annotations

from typing import Any

import geopandas as gpd

from src.differ.spatial_index import SpatialIndex
from src.logger import get_logger

log = get_logger(__name__)


class FeatureMatcher:
    """Correlates features from two GeoDataFrame versions."""

    def match_by_id(
        self,
        gdf1: gpd.GeoDataFrame,
        gdf2: gpd.GeoDataFrame,
        id_col: str = "id",
    ) -> dict[Any, Any]:
        """Map v1 feature IDs to v2 feature IDs using a shared key column.

        Returns a mapping {v1_id: v2_id} for features present in both datasets.
        """
        if id_col not in gdf1.columns or id_col not in gdf2.columns:
            log.warning("id_col_missing", column=id_col)
            return {}

        ids_v2 = set(gdf2[id_col].dropna().tolist())
        mapping: dict[Any, Any] = {}

        for fid in gdf1[id_col].dropna().tolist():
            if fid in ids_v2:
                mapping[fid] = fid

        log.debug("id_match_complete", matched=len(mapping))
        return mapping

    def match_by_attribute(
        self,
        gdf1: gpd.GeoDataFrame,
        gdf2: gpd.GeoDataFrame,
        col: str,
    ) -> dict[Any, Any]:
        """Map v1 → v2 by equality on *col*, keeping first match on collision."""
        if col not in gdf1.columns or col not in gdf2.columns:
            log.warning("attribute_col_missing", column=col)
            return {}

        v2_lookup: dict[Any, Any] = {}
        for _, row in gdf2.iterrows():
            val = row[col]
            if val not in v2_lookup:
                v2_lookup[val] = row.get("id", val)

        mapping: dict[Any, Any] = {}
        for _, row in gdf1.iterrows():
            val = row[col]
            if val in v2_lookup:
                src_id = row.get("id", val)
                mapping[src_id] = v2_lookup[val]

        log.debug("attribute_match_complete", col=col, matched=len(mapping))
        return mapping

    def match_by_spatial(
        self,
        gdf1: gpd.GeoDataFrame,
        gdf2: gpd.GeoDataFrame,
        tolerance: float = 0.001,
    ) -> dict[Any, Any]:
        """Map v1 → v2 features via centroid proximity within *tolerance* units.

        Uses an STRtree for O(n log n) nearest-neighbour queries rather than
        O(n²) brute-force distance checks.
        """
        if gdf2.empty:
            return {}

        index = SpatialIndex(gdf2)
        mapping: dict[Any, Any] = {}

        for pos1, row1 in gdf1.iterrows():
            centroid = row1.geometry.centroid
            pos2 = index.nearest(centroid)
            row2 = index.iloc(pos2)
            dist = centroid.distance(row2.geometry.centroid)

            if dist <= tolerance:
                src_id = row1.get("id", pos1)
                dst_id = row2.get("id", pos2)
                mapping[src_id] = dst_id

        log.debug("spatial_match_complete", tolerance=tolerance, matched=len(mapping))
        return mapping
