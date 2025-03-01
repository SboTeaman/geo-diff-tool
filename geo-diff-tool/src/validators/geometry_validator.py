"""Geometry validity checks."""

from __future__ import annotations

import math
from typing import Any

from shapely.geometry.base import BaseGeometry

from src.config import MAX_GEOMETRY_VERTICES
from src.exceptions import GeometryTooComplexError
from src.models import ValidationIssue


def validate_geometry(geom: BaseGeometry, feature_id: Any = None) -> list[ValidationIssue]:
    """Return a list of ValidationIssue for a single geometry.

    Checks: self-intersection, NaN/Inf coords, out-of-bounds lat/lon.
    """
    issues: list[ValidationIssue] = []

    if geom is None or geom.is_empty:
        issues.append(
            ValidationIssue(
                feature_id=feature_id,
                type="NULL_GEOMETRY",
                severity="ERROR",
                message="Geometry is null or empty",
            )
        )
        return issues

    if not geom.is_valid:
        issues.append(
            ValidationIssue(
                feature_id=feature_id,
                type="SELF_INTERSECTION",
                severity="ERROR",
                message=f"Invalid geometry: {geom.wkt[:120]}",
            )
        )

    coords = _extract_coords(geom)
    for x, y, *_ in coords:
        if math.isnan(x) or math.isinf(x) or math.isnan(y) or math.isinf(y):
            issues.append(
                ValidationIssue(
                    feature_id=feature_id,
                    type="NAN_INF_COORDS",
                    severity="ERROR",
                    message=f"Coordinate contains NaN or Inf: ({x}, {y})",
                )
            )
            break

        if not (-180.0 <= x <= 180.0):
            issues.append(
                ValidationIssue(
                    feature_id=feature_id,
                    type="OUT_OF_BOUNDS_LON",
                    severity="WARNING",
                    message=f"Longitude {x} outside [-180, 180]",
                )
            )

        if not (-90.0 <= y <= 90.0):
            issues.append(
                ValidationIssue(
                    feature_id=feature_id,
                    type="OUT_OF_BOUNDS_LAT",
                    severity="WARNING",
                    message=f"Latitude {y} outside [-90, 90]",
                )
            )

    return issues


def validate_geometry_complexity(
    geom: BaseGeometry,
    feature_id: Any = None,
    max_vertices: int = MAX_GEOMETRY_VERTICES,
) -> None:
    """Raise GeometryTooComplexError when vertex count exceeds max_vertices.

    Shapely's get_num_coordinates is faster than materialising coords list
    for large geometries, so we prefer it over len(list(geom.coords)).
    """
    from shapely import get_num_coordinates

    count = get_num_coordinates(geom)
    if count > max_vertices:
        raise GeometryTooComplexError(
            f"Feature {feature_id}: geometry has {count} vertices "
            f"(max {max_vertices})"
        )


def _extract_coords(geom: BaseGeometry) -> list[tuple[float, ...]]:
    """Flatten all coordinates from any geometry type."""
    from shapely.geometry import mapping

    coords: list[tuple[float, ...]] = []

    def _recurse(obj: Any) -> None:
        if isinstance(obj, (list, tuple)):
            if obj and isinstance(obj[0], (int, float)):
                coords.append(tuple(obj))  # type: ignore[arg-type]
            else:
                for item in obj:
                    _recurse(item)

    _recurse(mapping(geom).get("coordinates", []))
    return coords
