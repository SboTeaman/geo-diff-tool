"""Standalone diff runner — called as a subprocess by gis-data-pipeline API.

Usage: python run_diff.py <file_a> <file_b> <match_by> <id_col>
Outputs JSON to stdout.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# Redirect all logging to stderr so stdout is clean JSON
import logging
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

import structlog
structlog.configure(logger_factory=structlog.PrintLoggerFactory(file=sys.stderr))

import geopandas as gpd
from shapely.geometry import mapping as shapely_mapping
from src.differ.geometry_differ import GeometryDiffer
from src.differ.matcher import FeatureMatcher
from src.models import MatchStrategy

file_a, file_b, match_by, id_col = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]

strategy_map = {"id": "ID", "attribute": "ATTRIBUTE", "spatial": "SPATIAL"}
strategy = MatchStrategy[strategy_map.get(match_by, "ATTRIBUTE")]

gdf1 = gpd.read_file(file_a)
gdf2 = gpd.read_file(file_b)

result = GeometryDiffer().compare_datasets(
    gdf1, gdf2, FeatureMatcher(), strategy=strategy, id_col=id_col
)

def _safe(v):
    try:
        if v is None:
            return None
        if isinstance(v, float) and math.isnan(v):
            return None
        return v
    except Exception:
        return str(v)

def row_to_feat(row, fid):
    geom = dict(shapely_mapping(row.geometry)) if row.geometry is not None else None
    props = {k: _safe(v) for k, v in row.items() if k != "geometry"}
    return {"id": str(fid), "geometry": geom, "properties": props}

v1 = {row[id_col]: row for _, row in gdf1.iterrows() if id_col in gdf1.columns}
v2 = {row[id_col]: row for _, row in gdf2.iterrows() if id_col in gdf2.columns}

out = {
    "summary": {
        "added": len(result.added),
        "removed": len(result.removed),
        "modified": len(result.modified),
        "unchanged": len(result.unchanged),
    },
    "added": [row_to_feat(v2[fid], fid) for fid in result.added if fid in v2],
    "removed": [row_to_feat(v1[fid], fid) for fid in result.removed if fid in v1],
    "modified": [
        {
            "before": row_to_feat(v1[m.feature_id], m.feature_id) if m.feature_id in v1 else {},
            "after": row_to_feat(v2[m.feature_id], m.feature_id) if m.feature_id in v2 else {},
            "changed_fields": list(m.attribute_changes.keys()),
        }
        for m in result.modified
    ],
}

print(json.dumps(out))
