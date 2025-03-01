"""'stats' CLI command — dataset statistics."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click
import geopandas as gpd

from src.config import check_extension, check_file_size, validate_input_path
from src.logger import get_logger

log = get_logger(__name__)


@click.command("stats")
@click.argument("file_path")
@click.option("--output", "-o", default=None, help="Write JSON stats to this path.")
@click.option("--verbose", is_flag=True, default=False, help="Enable debug logging.")
def stats_cmd(file_path: str, output: str | None, verbose: bool) -> None:
    """Print summary statistics for a geospatial dataset."""
    from src.logger import configure_logging

    configure_logging(verbose=verbose)

    path = validate_input_path(file_path)
    check_file_size(path)
    check_extension(path)

    gdf = gpd.read_file(path)
    stats = _compute_stats(gdf)

    click.echo(json.dumps(stats, indent=2, default=str))

    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(stats, indent=2, default=str), encoding="utf-8")
        click.echo(f"Stats written to {out_path}")


def _compute_stats(gdf: gpd.GeoDataFrame) -> dict[str, Any]:
    """Compute feature count, CRS, geometry types, and numeric column stats."""
    geom_types = gdf.geometry.geom_type.value_counts().to_dict()
    crs = str(gdf.crs) if gdf.crs else "unknown"

    numeric_cols = gdf.select_dtypes("number").columns.tolist()
    numeric_stats: dict[str, Any] = {}
    for col in numeric_cols:
        s = gdf[col].dropna()
        if not s.empty:
            numeric_stats[col] = {
                "min": float(s.min()),
                "max": float(s.max()),
                "mean": float(s.mean()),
                "null_count": int(gdf[col].isna().sum()),
            }

    return {
        "feature_count": len(gdf),
        "crs": crs,
        "columns": list(gdf.columns),
        "geometry_types": geom_types,
        "numeric_stats": numeric_stats,
        "total_area": float(gdf.geometry.area.sum()),
        "bounds": gdf.geometry.total_bounds.tolist(),
    }
