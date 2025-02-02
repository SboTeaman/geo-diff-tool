import os
from pathlib import Path

import geopandas as gpd
from geoalchemy2.shape import from_shape
from shapely.geometry.base import BaseGeometry
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.logging_config import get_logger
from src.models import Dataset, Feature

logger = get_logger(__name__)

ALLOWED_EXTENSIONS = {".geojson", ".shp", ".gpkg"}
MAX_VERTICES = 100_000


def _count_vertices(geom: BaseGeometry) -> int:
    coords = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    total = 0
    for part in coords:
        if hasattr(part, "exterior"):
            total += len(part.exterior.coords)
            for interior in part.interiors:
                total += len(interior.coords)
        elif hasattr(part, "coords"):
            total += len(list(part.coords))
    return total


def _validate_path(path: Path, base_dir: Path | None = None) -> None:
    # Traversal check must run before any resolution or extension checks
    raw = str(path)
    if ".." in raw or raw.startswith("/etc") or raw.startswith("/proc"):
        raise ValueError(f"Suspicious path detected: {path}")

    resolved = path.resolve()
    if base_dir is not None:
        try:
            resolved.relative_to(base_dir.resolve())
        except ValueError as exc:
            raise ValueError(f"Path traversal detected: {path}") from exc

    suffix = path.suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{suffix}'. Allowed: {ALLOWED_EXTENSIONS}"
        )


def _validate_file_size(path: Path) -> None:
    size = os.path.getsize(path)
    if size > settings.MAX_FILE_SIZE_BYTES:
        raise ValueError(
            f"File size {size} bytes exceeds limit {settings.MAX_FILE_SIZE_BYTES}"
        )


async def import_file(
    path: Path,
    dataset_name: str,
    crs: str,
    db: AsyncSession,
    chunk_size: int = 5000,
    skip_invalid: bool = True,
    base_dir: Path | None = None,
) -> Dataset:
    _validate_path(path, base_dir=base_dir)
    _validate_file_size(path)

    actual_crs = "EPSG:4326"  # after reprojection we always store in 4326
    dataset = Dataset(
        name=dataset_name,
        source_format=path.suffix.lower().lstrip("."),
        crs=actual_crs,  # store actual CRS, not the user-provided parameter
        feature_count=0,
    )
    db.add(dataset)
    await db.flush()

    total_imported = 0
    total_skipped = 0

    # GeoPandas does not support native chunked reading for all formats,
    # so we read fully then iterate in slices to bound memory per-batch.
    gdf = gpd.read_file(str(path))

    if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
        logger.info("Reprojecting to EPSG:4326", source_crs=str(gdf.crs))
        gdf = gdf.to_crs(epsg=4326)

    for start in range(0, len(gdf), chunk_size):
        chunk = gdf.iloc[start : start + chunk_size]
        features_to_add: list[Feature] = []

        for idx, row in chunk.iterrows():
            geom = row.geometry
            if geom is None or geom.is_empty or not geom.is_valid:
                logger.warning("Skipping invalid geometry", row_index=idx)
                total_skipped += 1
                if not skip_invalid:
                    raise ValueError(f"Invalid geometry at row {idx}")
                continue

            vertex_count = _count_vertices(geom)
            if vertex_count > MAX_VERTICES:
                logger.warning(
                    "Geometry too complex, skipping",
                    row_index=idx,
                    vertices=vertex_count,
                )
                total_skipped += 1
                if not skip_invalid:
                    raise ValueError(
                        f"Geometry at row {idx} exceeds vertex limit ({vertex_count})"
                    )
                continue

            props = {
                k: v
                for k, v in row.items()
                if k != "geometry" and v is not None
            }
            # Convert non-serialisable types to str for JSONB safety
            props = {
                k: (v.isoformat() if hasattr(v, "isoformat") else v)
                for k, v in props.items()
            }

            feature = Feature(
                dataset_id=dataset.id,
                geom=from_shape(geom, srid=4326),
                properties=props,
            )
            features_to_add.append(feature)

        db.add_all(features_to_add)
        await db.flush()
        total_imported += len(features_to_add)
        logger.info(
            "Chunk imported",
            chunk_start=start,
            imported=len(features_to_add),
        )

    # Refresh dataset feature_count
    result = await db.execute(
        select(Dataset).where(Dataset.id == dataset.id)
    )
    ds = result.scalar_one()
    ds.feature_count = total_imported
    await db.flush()

    logger.info(
        "Import complete",
        dataset_id=dataset.id,
        imported=total_imported,
        skipped=total_skipped,
    )
    return ds
