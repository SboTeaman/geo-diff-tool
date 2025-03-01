"""Attribute quality checks for GeoDataFrames."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
import pandas as pd

from src.models import ValidationIssue

NULL_THRESHOLD = 0.5  # warn when > 50 % of values in a column are null


def validate_attributes(
    gdf: gpd.GeoDataFrame,
    feature_id_col: str = "id",
) -> list[ValidationIssue]:
    """Return attribute-level ValidationIssues for an entire GeoDataFrame.

    Checks: NULL ratio per column, type consistency (mixed types within
    object columns), and trivial range checks for numeric fields.
    """
    issues: list[ValidationIssue] = []

    non_geom = [c for c in gdf.columns if c != "geometry"]

    for col in non_geom:
        series = gdf[col]
        null_ratio = series.isna().mean()

        if null_ratio > NULL_THRESHOLD:
            issues.append(
                ValidationIssue(
                    feature_id=None,
                    type="HIGH_NULL_RATIO",
                    severity="WARNING",
                    message=f"Column '{col}' has {null_ratio:.0%} null values",
                )
            )

        if series.dtype == object:
            types_found = {type(v).__name__ for v in series.dropna()}
            if len(types_found) > 1:
                issues.append(
                    ValidationIssue(
                        feature_id=None,
                        type="MIXED_TYPES",
                        severity="WARNING",
                        message=f"Column '{col}' contains mixed types: {types_found}",
                    )
                )

        if pd.api.types.is_numeric_dtype(series):
            issues.extend(_check_numeric_range(series, col))

    if feature_id_col in gdf.columns:
        dup_ids = gdf[gdf[feature_id_col].duplicated()][feature_id_col].tolist()
        for dup in dup_ids:
            issues.append(
                ValidationIssue(
                    feature_id=dup,
                    type="DUPLICATE_ID",
                    severity="ERROR",
                    message=f"Duplicate value in '{feature_id_col}': {dup}",
                )
            )

    return issues


def _check_numeric_range(series: pd.Series, col_name: str) -> list[ValidationIssue]:
    """Emit INFO issues for extreme numeric outliers (> 5 std from mean)."""
    issues: list[ValidationIssue] = []
    clean = series.dropna()
    if len(clean) < 2:
        return issues

    mean, std = clean.mean(), clean.std()
    if std == 0:
        return issues

    outliers = clean[(clean - mean).abs() > 5 * std]
    for idx, val in outliers.items():
        issues.append(
            ValidationIssue(
                feature_id=idx,
                type="NUMERIC_OUTLIER",
                severity="INFO",
                message=f"Column '{col_name}' value {val} is > 5σ from mean ({mean:.2f})",
            )
        )

    return issues
