"""'merge-reports' CLI command — combine multiple JSON diff reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click

from src.config import validate_input_path
from src.logger import get_logger

log = get_logger(__name__)


@click.command("merge-reports")
@click.argument("report_files", nargs=-1, required=True)
@click.option("--output", "-o", required=True, help="Output merged JSON path.")
@click.option("--verbose", is_flag=True, default=False, help="Enable debug logging.")
def merge_reports_cmd(report_files: tuple[str, ...], output: str, verbose: bool) -> None:
    """Merge multiple JSON diff reports into a single aggregate report."""
    from src.logger import configure_logging

    configure_logging(verbose=verbose)

    reports: list[dict[str, Any]] = []
    for raw_path in report_files:
        path = validate_input_path(raw_path)
        data = json.loads(path.read_text(encoding="utf-8"))
        reports.append(data)
        log.debug("loaded_report", path=str(path))

    merged = _merge(reports)

    out_path = Path(output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(merged, indent=2, default=str), encoding="utf-8")

    click.echo(f"Merged {len(reports)} reports into {out_path}")


def _merge(reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate report lists and sum numeric summary fields."""
    merged: dict[str, Any] = {
        "report_count": len(reports),
        "summary": {"ADDED": 0, "REMOVED": 0, "MODIFIED": 0, "UNCHANGED": 0},
        "added": [],
        "removed": [],
        "modified": [],
        "unchanged": [],
        "sources": [],
    }

    for report in reports:
        for key in ("ADDED", "REMOVED", "MODIFIED", "UNCHANGED"):
            merged["summary"][key] += report.get("summary", {}).get(key, 0)

        merged["added"].extend(report.get("added", []))
        merged["removed"].extend(report.get("removed", []))
        merged["modified"].extend(report.get("modified", []))
        merged["unchanged"].extend(report.get("unchanged", []))
        merged["sources"].append(report.get("metadata", {}).get("source", "unknown"))

    return merged
