import io
import json
import tempfile
from pathlib import Path

import geopandas as gpd
from geoalchemy2.functions import ST_AsGeoJSON
from shapely.geometry import shape
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.logging_config import get_logger
from src.models import Feature

logger = get_logger(__name__)

MAX_EXPORT_ROWS = 100_000


async def export_dataset(
    dataset_id: int,
    fmt: str,
    db: AsyncSession,
) -> tuple[bytes, bool]:
    stmt = select(
        Feature.id,
        Feature.properties,
        ST_AsGeoJSON(Feature.geom).label("geom_json"),
    ).where(Feature.dataset_id == dataset_id).limit(MAX_EXPORT_ROWS)

    result = await db.execute(stmt)
    rows = result.fetchall()
    truncated = len(rows) == MAX_EXPORT_ROWS

    if not rows:
        return b"", False

    features_geojson = [
        {
            "type": "Feature",
            "id": row.id,
            "geometry": json.loads(row.geom_json),
            "properties": row.properties or {},
        }
        for row in rows
    ]

    gdf = gpd.GeoDataFrame.from_features(features_geojson, crs="EPSG:4326")

    if fmt == "geojson":
        return gdf.to_json().encode("utf-8"), truncated

    # geopackage requires a file path
    with tempfile.NamedTemporaryFile(suffix=".gpkg", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        gdf.to_file(str(tmp_path), driver="GPKG")
        return tmp_path.read_bytes(), truncated
    finally:
        tmp_path.unlink(missing_ok=True)
