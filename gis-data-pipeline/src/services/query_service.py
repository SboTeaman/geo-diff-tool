import json
from typing import Any

from geoalchemy2 import WKTElement
from geoalchemy2.functions import (
    ST_AsGeoJSON,
    ST_Contains,
    ST_Crosses,
    ST_Intersects,
    ST_MakeEnvelope,
    ST_Touches,
    ST_Within,
)
from shapely.geometry import shape
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.logging_config import get_logger
from src.models import Dataset, Feature
from src.schemas import BboxQuery, DatasetMeta, FeatureGeoJSON

logger = get_logger(__name__)

MAX_SPATIAL_RESULTS = 10_000

_PREDICATE_MAP = {
    "intersects": ST_Intersects,
    "contains": ST_Contains,
    "within": ST_Within,
    "touches": ST_Touches,
    "crosses": ST_Crosses,
}

# Columns that map to dedicated Feature columns (not JSONB properties)
_COLUMN_ATTR_MAP = {"dataset_id", "import_date"}


def _row_to_feature(row: Any) -> FeatureGeoJSON:
    geom_dict: dict[str, Any] = (
        json.loads(row.geom_json)
        if isinstance(row.geom_json, str)
        else row.geom_json
    )
    return FeatureGeoJSON(
        id=row.id,
        geometry=geom_dict,
        properties=row.properties or {},
    )


async def bbox_query(
    bbox: BboxQuery,
    attr_filters: dict[str, Any],
    limit: int,
    cursor: int | None,
    db: AsyncSession,
) -> list[FeatureGeoJSON]:
    envelope = ST_MakeEnvelope(bbox.minx, bbox.miny, bbox.maxx, bbox.maxy, 4326)

    stmt = (
        select(
            Feature.id,
            Feature.properties,
            ST_AsGeoJSON(Feature.geom).label("geom_json"),
        )
        .where(ST_Intersects(Feature.geom, envelope))
        .order_by(Feature.id)
        .limit(limit)
    )

    if cursor is not None:
        stmt = stmt.where(Feature.id > cursor)

    for col_name, col_value in attr_filters.items():
        if col_name == "dataset_id":
            stmt = stmt.where(Feature.dataset_id == int(col_value))
        elif col_name == "import_date":
            stmt = stmt.where(Feature.import_date == col_value)
        else:
            # Filter inside JSONB properties
            stmt = stmt.where(
                Feature.properties[col_name].astext == str(col_value)
            )

    result = await db.execute(stmt)
    rows = result.fetchall()
    return [_row_to_feature(row) for row in rows]


async def spatial_query(
    geometry: dict[str, Any],
    query_type: str,
    db: AsyncSession,
) -> list[FeatureGeoJSON]:
    predicate_fn = _PREDICATE_MAP.get(query_type)
    if predicate_fn is None:
        raise ValueError(f"Unknown query_type: {query_type}")

    geom = shape(geometry)
    input_geom = WKTElement(geom.wkt, srid=4326)

    stmt = select(
        Feature.id,
        Feature.properties,
        ST_AsGeoJSON(Feature.geom).label("geom_json"),
    ).where(predicate_fn(Feature.geom, input_geom)).limit(MAX_SPATIAL_RESULTS)

    result = await db.execute(stmt)
    rows = result.fetchall()
    if len(rows) == MAX_SPATIAL_RESULTS:
        logger.warning(
            "spatial_query hit result cap of %d rows", MAX_SPATIAL_RESULTS
        )
    return [_row_to_feature(row) for row in rows]


async def list_datasets(db: AsyncSession) -> list[DatasetMeta]:
    stmt = select(Dataset).order_by(Dataset.id)
    result = await db.execute(stmt)
    datasets = result.scalars().all()
    return [DatasetMeta.model_validate(ds) for ds in datasets]
