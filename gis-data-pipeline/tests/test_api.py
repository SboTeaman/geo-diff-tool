import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_no_auth(test_client: AsyncClient) -> None:
    resp = await test_client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_features_requires_auth(test_client: AsyncClient) -> None:
    # Use a fresh client without the API key header
    from httpx import ASGITransport, AsyncClient as PlainClient
    from src.api.routes import app

    transport = ASGITransport(app=app)
    async with PlainClient(transport=transport, base_url="http://test") as anon:
        resp = await anon.get(
            "/api/v1/features",
            params={"minx": 15.0, "miny": 50.0, "maxx": 25.0, "maxy": 55.0},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_export_requires_auth(test_client: AsyncClient) -> None:
    from httpx import ASGITransport, AsyncClient as PlainClient
    from src.api.routes import app

    transport = ASGITransport(app=app)
    async with PlainClient(transport=transport, base_url="http://test") as anon:
        resp = await anon.get("/api/v1/datasets/1/export")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_bbox_query_returns_feature_collection(test_client: AsyncClient) -> None:
    resp = await test_client.get(
        "/api/v1/features",
        params={"minx": 15.0, "miny": 50.0, "maxx": 25.0, "maxy": 55.0},
    )
    # 200 even if DB is empty — returns empty FeatureCollection
    assert resp.status_code == 200
    body = resp.json()
    assert body["type"] == "FeatureCollection"
    assert isinstance(body["features"], list)


@pytest.mark.asyncio
async def test_invalid_bbox_returns_400_missing_param(test_client: AsyncClient) -> None:
    # Only 3 bbox values (missing maxy)
    resp = await test_client.get(
        "/api/v1/features",
        params={"minx": 15.0, "miny": 50.0, "maxx": 25.0},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_invalid_bbox_minx_gt_maxx(test_client: AsyncClient) -> None:
    resp = await test_client.get(
        "/api/v1/features",
        params={"minx": 25.0, "miny": 50.0, "maxx": 15.0, "maxy": 55.0},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_unknown_filter_ignored(test_client: AsyncClient) -> None:
    # unknown_param should be silently ignored, not cause 400
    resp = await test_client.get(
        "/api/v1/features",
        params={
            "minx": 15.0,
            "miny": 50.0,
            "maxx": 25.0,
            "maxy": 55.0,
            "unknown_param": "should_be_ignored",
        },
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_datasets_endpoint(test_client: AsyncClient) -> None:
    resp = await test_client.get("/api/v1/datasets")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_spatial_query_invalid_type(test_client: AsyncClient) -> None:
    resp = await test_client.post(
        "/api/v1/features/spatial-query",
        json={
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[15.0, 50.0], [25.0, 50.0], [25.0, 55.0], [15.0, 55.0], [15.0, 50.0]]
                ],
            },
            "query_type": "invalid_type",
        },
    )
    assert resp.status_code == 422
