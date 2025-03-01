"""Thin wrapper around Shapely STRtree for reusable spatial indexing."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
from shapely import STRtree
from shapely.geometry.base import BaseGeometry


class SpatialIndex:
    """Wraps STRtree with GeoDataFrame-aware nearest-neighbour lookup."""

    def __init__(self, gdf: gpd.GeoDataFrame) -> None:
        self._gdf = gdf.reset_index(drop=True)
        self._tree = STRtree(self._gdf.geometry.values)

    def nearest(self, geom: BaseGeometry) -> int:
        """Return the positional index of the nearest geometry."""
        result = self._tree.nearest(geom)
        # STRtree.nearest returns a scalar or 1-element array
        return int(result) if not hasattr(result, "__len__") else int(result[0])

    def query_within(self, geom: BaseGeometry, distance: float) -> list[int]:
        """Return positional indices of geometries within *distance* of geom."""
        return list(self._tree.query(geom.buffer(distance), predicate="intersects"))

    def iloc(self, pos: int) -> Any:
        """Return the GeoDataFrame row at positional index *pos*."""
        return self._gdf.iloc[pos]
