import json
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import _sliding_window_check, get_db_dep, rate_limiter, verify_api_key
from src.config import settings
from src.logging_config import configure_logging, get_logger
from src.schemas import (
    BboxQuery,
    DatasetMeta,
    FeatureCollection,
    SpatialQueryInput,
)
from src.services import export_service, query_service

configure_logging()
logger = get_logger(__name__)

app = FastAPI(
    title="GIS Data Pipeline API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# per-api-key export rate tracking: {api_key: [monotonic timestamp, ...]}
_export_log: dict[str, list[float]] = defaultdict(list)

AuthDep = Annotated[str, Depends(verify_api_key)]
DbDep = Annotated[AsyncSession, Depends(get_db_dep)]


def _check_export_rate(api_key: str) -> None:
    _sliding_window_check(
        store=_export_log,
        key=api_key,
        limit=settings.MAX_EXPORT_PER_HOUR,
        window_seconds=3600.0,
        error_detail="Export rate limit exceeded",
    )


def _filter_known_params(raw_params: dict[str, Any]) -> dict[str, Any]:
    filtered: dict[str, Any] = {}
    for key, value in raw_params.items():
        if key in settings.FILTERABLE_COLUMNS:
            filtered[key] = value
        else:
            logger.warning("Unknown filter parameter ignored", param=key)
    return filtered


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/api/v1/features",
    response_model=FeatureCollection,
    tags=["features"],
    dependencies=[Depends(rate_limiter)],
)
async def list_features(
    api_key: AuthDep,
    db: DbDep,
    request: Request,
    minx: float = Query(..., description="Bounding box min longitude"),
    miny: float = Query(..., description="Bounding box min latitude"),
    maxx: float = Query(..., description="Bounding box max longitude"),
    maxy: float = Query(..., description="Bounding box max latitude"),
    limit: int = Query(100, ge=1, le=1000),
    cursor: int | None = Query(None, ge=0),
) -> FeatureCollection:
    try:
        bbox = BboxQuery(minx=minx, miny=miny, maxx=maxx, maxy=maxy)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    known_query_keys = {"minx", "miny", "maxx", "maxy", "limit", "cursor"}
    extra_params = {
        k: v
        for k, v in request.query_params.items()
        if k not in known_query_keys
    }
    attr_filters = _filter_known_params(extra_params)

    # Fetch limit+1 to detect whether a next page exists
    features = await query_service.bbox_query(
        bbox=bbox,
        attr_filters=attr_filters,
        limit=limit + 1,
        cursor=cursor,
        db=db,
    )
    has_more = len(features) > limit
    if has_more:
        features = features[:limit]
    next_cursor = features[-1].id if (features and has_more) else None
    return FeatureCollection(
        features=features,
        next_cursor=next_cursor,
    )


@app.post(
    "/api/v1/features/spatial-query",
    response_model=FeatureCollection,
    tags=["features"],
    dependencies=[Depends(rate_limiter)],
)
async def spatial_query(
    api_key: AuthDep,
    db: DbDep,
    body: SpatialQueryInput,
) -> FeatureCollection:
    features = await query_service.spatial_query(
        geometry=body.geometry,
        query_type=body.query_type,
        db=db,
    )
    return FeatureCollection(features=features)


@app.get(
    "/api/v1/datasets",
    response_model=list[DatasetMeta],
    tags=["datasets"],
    dependencies=[Depends(rate_limiter)],
)
async def list_datasets(
    api_key: AuthDep,
    db: DbDep,
) -> list[DatasetMeta]:
    return await query_service.list_datasets(db=db)


@app.get(
    "/api/v1/datasets/{dataset_id}/export",
    tags=["datasets"],
    dependencies=[Depends(rate_limiter)],
)
async def export_dataset(
    dataset_id: int,
    api_key: AuthDep,
    db: DbDep,
    fmt: str = Query("geojson", alias="format"),
) -> Response:
    _check_export_rate(api_key)

    allowed_formats = {"geojson", "gpkg"}
    if fmt not in allowed_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format. Allowed: {allowed_formats}",
        )

    data, truncated = await export_service.export_dataset(
        dataset_id=dataset_id, fmt=fmt, db=db
    )
    media_type = (
        "application/geo+json"
        if fmt == "geojson"
        else "application/geopackage+sqlite3"
    )
    headers: dict[str, str] = {
        "Content-Disposition": (
            f'attachment; filename="dataset_{dataset_id}.{fmt}"'
        )
    }
    if truncated:
        headers["X-Truncated"] = "true"
    return Response(
        content=data,
        media_type=media_type,
        headers=headers,
    )


@app.post(
    "/api/v1/import",
    tags=["datasets"],
    dependencies=[Depends(rate_limiter)],
)
async def import_dataset(
    api_key: AuthDep,
    db: DbDep,
    file: UploadFile = File(...),
    name: str | None = Query(None, description="Nazwa datasetu (domyślnie: nazwa pliku)"),
    crs: str = Query("EPSG:4326"),
) -> dict[str, Any]:
    """Import GeoJSON / GPKG / SHP file into PostGIS."""
    import tempfile

    from src.services.import_service import import_file as svc_import

    suffix = Path(file.filename or "upload.geojson").suffix.lower() or ".geojson"
    dataset_name = name or Path(file.filename or "upload").stem

    tmp_root = Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp) / f"upload{suffix}"
        tmp_path.write_bytes(await file.read())
        try:
            ds = await svc_import(
                path=tmp_path,
                dataset_name=dataset_name,
                crs=crs,
                db=db,
                base_dir=tmp_root,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

    return {"dataset_id": ds.id, "feature_count": ds.feature_count, "name": ds.name}


@app.post(
    "/api/v1/diff",
    tags=["diff"],
    dependencies=[Depends(rate_limiter)],
)
async def diff_geojson(
    api_key: AuthDep,
    file_a: UploadFile = File(..., description="Original GeoJSON file"),
    file_b: UploadFile = File(..., description="Updated GeoJSON file"),
    match_by: str = Query("attribute", regex="^(id|attribute|spatial)$"),
) -> dict[str, Any]:
    """Compare two GeoJSON files using geo-diff-tool and return structured diff results."""
    import asyncio
    import geopandas as gpd
    import sys as _sys

    geo_diff_root = Path(__file__).parent.parent.parent.parent / "geo-diff-tool"
    runner_script = geo_diff_root / "run_diff.py"

    if not runner_script.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="geo-diff-tool runner not found",
        )

    with tempfile.TemporaryDirectory() as tmp:
        path_a = Path(tmp) / "file_a.geojson"
        path_b = Path(tmp) / "file_b.geojson"
        path_a.write_bytes(await file_a.read())
        path_b.write_bytes(await file_b.read())

        # Pick id_col: first non-geometry column (for attribute matching)
        try:
            gdf_peek = gpd.read_file(str(path_a))
            non_geom = [c for c in gdf_peek.columns if c != "geometry"]
            id_col = "id" if "id" in non_geom else (non_geom[0] if non_geom else "id")
        except Exception:
            id_col = "id"

        try:
            proc = await asyncio.create_subprocess_exec(
                _sys.executable, str(runner_script),
                str(path_a), str(path_b), match_by, id_col,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
        except asyncio.TimeoutError as exc:
            raise HTTPException(status_code=504, detail="Diff timed out") from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Subprocess error: {exc}") from exc

    if proc.returncode != 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Diff failed: {stderr.decode(errors='replace')[:500]}",
        )

    try:
        return json.loads(stdout.decode())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse diff output: {exc}") from exc
