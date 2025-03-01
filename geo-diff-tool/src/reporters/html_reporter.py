"""Interactive HTML map report using Folium."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import folium
import geopandas as gpd

from src.logger import get_logger
from src.models import ChangeType, DiffResult, FeatureDiff
from src.reporters.base_reporter import BaseReporter

log = get_logger(__name__)

_COLORS: dict[str, str] = {
    ChangeType.ADDED.value: "#2ecc71",
    ChangeType.REMOVED.value: "#e74c3c",
    ChangeType.MODIFIED.value: "#f39c12",
    ChangeType.UNCHANGED.value: "#3498db",
}


class HtmlReporter(BaseReporter):
    """Produces a Folium-based interactive diff map."""

    def __init__(
        self,
        gdf1: gpd.GeoDataFrame | None = None,
        gdf2: gpd.GeoDataFrame | None = None,
        id_col: str = "id",
    ) -> None:
        self._gdf1 = gdf1
        self._gdf2 = gdf2
        self._id_col = id_col

    def generate(self, diff_result: DiffResult, output_path: Path) -> None:
        """Render an interactive Folium map and write to output_path."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fmap = folium.Map(location=[0, 0], zoom_start=2, tiles="CartoDB positron")
        self._add_legend(fmap)

        if self._gdf2 is not None:
            self._add_layer(fmap, self._gdf2, diff_result, use_v2=True)
        elif self._gdf1 is not None:
            self._add_layer(fmap, self._gdf1, diff_result, use_v2=False)

        fmap.save(str(output_path))
        log.info("html_report_written", path=str(output_path))

    def _add_layer(
        self,
        fmap: folium.Map,
        gdf: gpd.GeoDataFrame,
        diff: DiffResult,
        use_v2: bool,
    ) -> None:
        added_ids = set(diff.added)
        removed_ids = set(diff.removed)
        modified_ids = {fd.feature_id for fd in diff.modified}
        id_col = self._id_col

        for _, row in gdf.iterrows():
            fid = row.get(id_col, row.name)
            if fid in added_ids:
                color = _COLORS[ChangeType.ADDED.value]
                label = "ADDED"
            elif fid in removed_ids:
                color = _COLORS[ChangeType.REMOVED.value]
                label = "REMOVED"
            elif fid in modified_ids:
                color = _COLORS[ChangeType.MODIFIED.value]
                label = "MODIFIED"
            else:
                color = _COLORS[ChangeType.UNCHANGED.value]
                label = "UNCHANGED"

            geom = row.geometry
            if geom is None or geom.is_empty:
                continue

            tooltip = f"ID: {fid} | {label}"
            folium.GeoJson(
                geom.__geo_interface__,
                style_function=lambda _f, c=color: {
                    "fillColor": c,
                    "color": c,
                    "weight": 1.5,
                    "fillOpacity": 0.45,
                },
                tooltip=tooltip,
            ).add_to(fmap)

    def _add_legend(self, fmap: folium.Map) -> None:
        html = "<div style='position:fixed;bottom:30px;left:30px;z-index:1000;background:white;padding:10px;border:1px solid #ccc'>"
        for label, color in _COLORS.items():
            html += f"<div><span style='background:{color};display:inline-block;width:12px;height:12px;margin-right:6px'></span>{label}</div>"
        html += "</div>"
        fmap.get_root().html.add_child(folium.Element(html))
