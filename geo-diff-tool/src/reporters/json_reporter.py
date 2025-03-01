"""JSON serialisation of DiffResult."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from src.logger import get_logger
from src.models import DiffResult, FeatureDiff, GeomDiffResult
from src.reporters.base_reporter import BaseReporter

log = get_logger(__name__)


class JsonReporter(BaseReporter):
    """Writes a DiffResult to a JSON file."""

    def generate(self, diff_result: DiffResult, output_path: Path) -> None:
        """Serialise diff_result and write to output_path."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = _serialise(diff_result)

        with output_path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, default=str)

        log.info("json_report_written", path=str(output_path))


def _serialise(diff: DiffResult) -> dict[str, Any]:
    """Convert DiffResult to a plain dict suitable for JSON encoding."""
    return {
        "summary": diff.summary,
        "total_features_v1": diff.total_features_v1,
        "total_features_v2": diff.total_features_v2,
        "match_strategy": diff.match_strategy.value,
        "metadata": diff.metadata,
        "added": diff.added,
        "removed": diff.removed,
        "unchanged": diff.unchanged,
        "modified": [_serialise_feature_diff(fd) for fd in diff.modified],
    }


def _serialise_feature_diff(fd: FeatureDiff) -> dict[str, Any]:
    result: dict[str, Any] = {
        "feature_id": fd.feature_id,
        "change_type": fd.change_type.value,
        "attribute_changes": {
            col: {"from": str(v1), "to": str(v2)}
            for col, (v1, v2) in fd.attribute_changes.items()
        },
    }
    if fd.geometry_diff is not None:
        gd = fd.geometry_diff
        result["geometry_diff"] = {
            "change_type": gd.change_type.value,
            "area_delta": gd.area_delta,
            "hausdorff_distance": gd.hausdorff_distance,
            "symmetric_difference_area": gd.symmetric_difference_area,
        }
    return result
