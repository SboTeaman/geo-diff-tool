"""Main CLI entry point for geo-diff-tool."""

from __future__ import annotations

import click

from src.commands.compare import compare_cmd
from src.commands.merge import merge_reports_cmd
from src.commands.stats import stats_cmd
from src.commands.validate import validate_cmd


@click.group("geo-diff")
@click.version_option(package_name="geo-diff-tool")
def geo_diff() -> None:
    """geo-diff-tool: compare, validate, and report geospatial dataset differences."""


geo_diff.add_command(compare_cmd, name="compare")
geo_diff.add_command(validate_cmd, name="validate")
geo_diff.add_command(stats_cmd, name="stats")
geo_diff.add_command(merge_reports_cmd, name="merge-reports")


if __name__ == "__main__":
    geo_diff()
