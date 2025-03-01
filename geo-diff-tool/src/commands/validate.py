"""'validate' CLI command implementation."""

from __future__ import annotations

import json
from pathlib import Path

import click
import geopandas as gpd

from src.config import check_extension, check_file_size, validate_input_path
from src.logger import get_logger
from src.models import ValidationIssue
from src.validators.attribute_validator import validate_attributes
from src.validators.geometry_validator import validate_geometry, validate_geometry_complexity
from src.validators.topology_validator import validate_topology

log = get_logger(__name__)


@click.command("validate")
@click.argument("file_path")
@click.option("--output", "-o", default=None, help="Write JSON report to this path.")
@click.option("--id-col", default="id", show_default=True, help="Feature ID column.")
@click.option("--max-vertices", default=100_000, show_default=True, help="Max geometry vertices.")
@click.option("--verbose", is_flag=True, default=False, help="Enable debug logging.")
def validate_cmd(
    file_path: str,
    output: str | None,
    id_col: str,
    max_vertices: int,
    verbose: bool,
) -> None:
    """Validate geometry, attributes, and topology of a geospatial dataset."""
    from src.logger import configure_logging

    configure_logging(verbose=verbose)

    path = validate_input_path(file_path)
    check_file_size(path)
    check_extension(path)

    log.info("loading_dataset", path=str(path))
    gdf = gpd.read_file(path)

    all_issues: list[ValidationIssue] = []

    for _, row in gdf.iterrows():
        fid = row.get(id_col, row.name)
        geom = row.geometry
        try:
            validate_geometry_complexity(geom, fid, max_vertices)
        except Exception as exc:
            all_issues.append(
                ValidationIssue(
                    feature_id=fid,
                    type="COMPLEXITY_ERROR",
                    severity="ERROR",
                    message=str(exc),
                )
            )
        all_issues.extend(validate_geometry(geom, fid))

    all_issues.extend(validate_attributes(gdf, id_col))
    all_issues.extend(validate_topology(gdf, id_col))

    errors = [i for i in all_issues if i.severity == "ERROR"]
    warnings = [i for i in all_issues if i.severity == "WARNING"]

    click.echo(f"Validation complete: {len(errors)} errors, {len(warnings)} warnings")

    if output:
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        serialised = [
            {"feature_id": i.feature_id, "type": i.type, "severity": i.severity, "message": i.message}
            for i in all_issues
        ]
        out_path.write_text(json.dumps(serialised, indent=2, default=str), encoding="utf-8")
        click.echo(f"Report written to {out_path}")

    if errors:
        raise SystemExit(1)
