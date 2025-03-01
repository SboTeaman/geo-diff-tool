"""'compare' CLI command implementation."""

from __future__ import annotations

from pathlib import Path

import click
import geopandas as gpd

from src.config import check_extension, check_file_size, validate_input_path
from src.differ.geometry_differ import GeometryDiffer
from src.differ.matcher import FeatureMatcher
from src.logger import get_logger
from src.models import MatchStrategy
from src.reporters.csv_reporter import CsvReporter
from src.reporters.html_reporter import HtmlReporter
from src.reporters.json_reporter import JsonReporter

log = get_logger(__name__)


@click.command("compare")
@click.argument("file_v1")
@click.argument("file_v2")
@click.option("--output", "-o", default="diff_result.json", help="Output file path.")
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["json", "csv", "html"]),
    default="json",
    show_default=True,
    help="Report format.",
)
@click.option("--id-col", default="id", show_default=True, help="Feature ID column name.")
@click.option(
    "--strategy",
    type=click.Choice(["ID", "ATTRIBUTE", "SPATIAL"]),
    default="ID",
    show_default=True,
    help="Feature matching strategy.",
)
@click.option("--tolerance", default=0.001, show_default=True, help="Geometry tolerance.")
@click.option("--verbose", is_flag=True, default=False, help="Enable debug logging.")
def compare_cmd(
    file_v1: str,
    file_v2: str,
    output: str,
    fmt: str,
    id_col: str,
    strategy: str,
    tolerance: float,
    verbose: bool,
) -> None:
    """Compare two geospatial datasets and report differences."""
    from src.logger import configure_logging

    configure_logging(verbose=verbose)

    path1 = validate_input_path(file_v1)
    path2 = validate_input_path(file_v2)
    check_file_size(path1)
    check_file_size(path2)
    check_extension(path1)
    check_extension(path2)

    log.info("loading_datasets", v1=str(path1), v2=str(path2))
    gdf1 = gpd.read_file(path1)
    gdf2 = gpd.read_file(path2)

    differ = GeometryDiffer()
    matcher = FeatureMatcher()
    match_strategy = MatchStrategy[strategy]

    diff = differ.compare_datasets(gdf1, gdf2, matcher, tolerance, id_col, match_strategy)

    out_path = Path(output)
    if fmt == "json":
        JsonReporter().generate(diff, out_path)
    elif fmt == "csv":
        CsvReporter().generate(diff, out_path)
    else:
        HtmlReporter(gdf1=gdf1, gdf2=gdf2, id_col=id_col).generate(diff, out_path)

    click.echo(f"Report written to {out_path}")
    click.echo(f"Summary: {diff.summary}")
