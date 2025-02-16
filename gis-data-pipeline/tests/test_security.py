import pytest
from httpx import ASGITransport, AsyncClient

from src.api.dependencies import _request_log
from src.api.routes import app
from src.services.transform_service import apply_operations


def test_sql_injection_in_transform_rejected() -> None:
    import geopandas as gpd
    from shapely.geometry import Point

    gdf = gpd.GeoDataFrame(
        {"col1": [1, 2], "geometry": [Point(0, 0), Point(1, 1)]},
        crs="EPSG:4326",
    )

    with pytest.raises(ValueError, match="forbidden SQL|Invalid field"):
        apply_operations(
            gdf,
            [{"type": "rename", "from": "col1", "to": "x'; DROP TABLE features; --"}],
        )


def test_sql_injection_drop_column_rejected() -> None:
    import geopandas as gpd
    from shapely.geometry import Point

    gdf = gpd.GeoDataFrame(
        {"col1": [1], "geometry": [Point(0, 0)]},
        crs="EPSG:4326",
    )

    with pytest.raises(ValueError, match="forbidden SQL|Invalid field"):
        apply_operations(
            gdf,
            [{"type": "drop", "column": "col1 OR 1=1--"}],
        )


@pytest.mark.asyncio
async def test_rate_limit_enforced(test_client: AsyncClient) -> None:
    from src.config import settings

    _request_log.clear()

    limit = settings.RATE_LIMIT_PER_MINUTE

    # Fill up the rate limit window using the /api/v1/datasets endpoint
    # (which goes through the rate_limiter dependency)
    for _ in range(limit):
        await test_client.get("/api/v1/datasets")

    # Next request must be rejected
    resp = await test_client.get("/api/v1/datasets")
    assert resp.status_code == 429


@pytest.mark.asyncio
async def test_cors_unknown_origin_blocked() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={
            "Origin": "http://evil.example.com",
            "x-api-key": "invalid-key-for-cors-test",
        },
    ) as client:
        resp = await client.get("/health")
        allow_origin = resp.headers.get("access-control-allow-origin", "")
        assert "evil.example.com" not in allow_origin


@pytest.mark.asyncio
async def test_wrong_api_key_rejected() -> None:
    from src.api.dependencies import _request_log

    _request_log.clear()

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"x-api-key": "completely-wrong-key"},
    ) as client:
        resp = await client.get(
            "/api/v1/features",
            params={"minx": 15.0, "miny": 50.0, "maxx": 25.0, "maxy": 55.0},
        )
    assert resp.status_code == 401
