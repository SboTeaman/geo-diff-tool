"""Attribute-level diff between two GeoDataFrame rows."""

from __future__ import annotations

import math
from typing import Any

import geopandas as gpd

from src.logger import get_logger

log = get_logger(__name__)


def diff_attributes(
    gdf1: gpd.GeoDataFrame,
    gdf2: gpd.GeoDataFrame,
    id_col: str = "id",
) -> dict[Any, dict[str, tuple[Any, Any]]]:
    """Return per-feature attribute changes between gdf1 and gdf2.

    Only features present in both datasets (matched by id_col) are compared.
    Geometry column is intentionally excluded — use GeometryDiffer for that.
    """
    skip_cols = {"geometry", id_col}

    v2_by_id: dict[Any, Any] = {
        row[id_col]: row for _, row in gdf2.iterrows() if id_col in gdf2.columns
    }

    changes: dict[Any, dict[str, tuple[Any, Any]]] = {}

    for _, row1 in gdf1.iterrows():
        fid = row1.get(id_col)
        if fid is None or fid not in v2_by_id:
            continue

        row2 = v2_by_id[fid]
        feature_changes: dict[str, tuple[Any, Any]] = {}

        common = set(row1.index) & set(row2.index) - skip_cols
        for col in common:
            v1, v2 = row1[col], row2[col]
            if not (_null(v1) and _null(v2)) and v1 != v2:
                feature_changes[col] = (v1, v2)

        if feature_changes:
            changes[fid] = feature_changes

    log.debug("attribute_diff_complete", features_with_changes=len(changes))
    return changes


def _null(value: Any) -> bool:
    if value is None:
        return True
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return False
