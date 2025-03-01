"""Core data models for geo-diff-tool."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ChangeType(str, Enum):
    """Describes how a feature changed between two dataset versions."""

    ADDED = "ADDED"
    REMOVED = "REMOVED"
    MODIFIED = "MODIFIED"
    UNCHANGED = "UNCHANGED"


class MatchStrategy(str, Enum):
    """Strategy used to correlate features across two datasets."""

    ID = "ID"
    ATTRIBUTE = "ATTRIBUTE"
    SPATIAL = "SPATIAL"


@dataclass
class ValidationIssue:
    """Single validation finding attached to a feature.

    Uses 'severity' levels consistent with typical QA pipelines so
    downstream tooling can filter on criticality without string parsing.
    """

    feature_id: Any
    type: str
    severity: str  # "ERROR" | "WARNING" | "INFO"
    message: str

    def __post_init__(self) -> None:
        allowed = {"ERROR", "WARNING", "INFO"}
        if self.severity not in allowed:
            raise ValueError(f"severity must be one of {allowed}, got {self.severity!r}")


@dataclass
class GeomDiffResult:
    """Result of comparing two individual geometries."""

    change_type: ChangeType
    area_delta: float
    hausdorff_distance: float
    symmetric_difference_area: float
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class FeatureDiff:
    """Diff record for a single matched feature pair."""

    feature_id: Any
    change_type: ChangeType
    geometry_diff: GeomDiffResult | None = None
    attribute_changes: dict[str, tuple[Any, Any]] = field(default_factory=dict)


@dataclass
class DiffResult:
    """Aggregated result of comparing two geospatial datasets."""

    total_features_v1: int
    total_features_v2: int
    added: list[Any] = field(default_factory=list)
    removed: list[Any] = field(default_factory=list)
    modified: list[FeatureDiff] = field(default_factory=list)
    unchanged: list[Any] = field(default_factory=list)
    match_strategy: MatchStrategy = MatchStrategy.ID
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def summary(self) -> dict[str, int]:
        """Return change count summary keyed by ChangeType name."""
        return {
            ChangeType.ADDED.value: len(self.added),
            ChangeType.REMOVED.value: len(self.removed),
            ChangeType.MODIFIED.value: len(self.modified),
            ChangeType.UNCHANGED.value: len(self.unchanged),
        }
