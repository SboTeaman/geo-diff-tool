"""CSV serialisation of DiffResult."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from src.logger import get_logger
from src.models import ChangeType, DiffResult
from src.reporters.base_reporter import BaseReporter

log = get_logger(__name__)


class CsvReporter(BaseReporter):
    """Writes a flat CSV summary of all changes in a DiffResult."""

    FIELDNAMES = [
        "feature_id",
        "change_type",
        "area_delta",
        "hausdorff_distance",
        "sym_diff_area",
        "attribute_changes",
    ]

    def generate(self, diff_result: DiffResult, output_path: Path) -> None:
        """Write one row per changed feature plus synthetic rows for adds/removes."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        rows = self._build_rows(diff_result)

        with output_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            writer.writerows(rows)

        log.info("csv_report_written", path=str(output_path), rows=len(rows))

    def _build_rows(self, diff: DiffResult) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []

        for fid in diff.added:
            rows.append(self._empty_row(fid, ChangeType.ADDED))

        for fid in diff.removed:
            rows.append(self._empty_row(fid, ChangeType.REMOVED))

        for fid in diff.unchanged:
            rows.append(self._empty_row(fid, ChangeType.UNCHANGED))

        for fd in diff.modified:
            gd = fd.geometry_diff
            rows.append(
                {
                    "feature_id": fd.feature_id,
                    "change_type": fd.change_type.value,
                    "area_delta": gd.area_delta if gd else "",
                    "hausdorff_distance": gd.hausdorff_distance if gd else "",
                    "sym_diff_area": gd.symmetric_difference_area if gd else "",
                    "attribute_changes": str(fd.attribute_changes) if fd.attribute_changes else "",
                }
            )

        return rows

    @staticmethod
    def _empty_row(fid: Any, change: ChangeType) -> dict[str, Any]:
        return {
            "feature_id": fid,
            "change_type": change.value,
            "area_delta": "",
            "hausdorff_distance": "",
            "sym_diff_area": "",
            "attribute_changes": "",
        }
