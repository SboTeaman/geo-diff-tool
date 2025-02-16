import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_export_geojson_empty_dataset(test_client: AsyncClient) -> None:
    resp = await test_client.get("/api/v1/datasets/9999/export?format=geojson")
    # dataset 9999 doesn't exist — service returns empty bytes → 200 with empty body
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/geo+json")


@pytest.mark.asyncio
async def test_export_unsupported_format(test_client: AsyncClient) -> None:
    resp = await test_client.get("/api/v1/datasets/1/export?format=csv")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_export_rate_limit_header(test_client: AsyncClient) -> None:
    # A single export should succeed (we have MAX_EXPORT_PER_HOUR = 10)
    resp = await test_client.get("/api/v1/datasets/1/export?format=geojson")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_spatial_query_valid(test_client: AsyncClient) -> None:
    resp = await test_client.post(
        "/api/v1/features/spatial-query",
        json={
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [15.0, 50.0],
                        [25.0, 50.0],
                        [25.0, 55.0],
                        [15.0, 55.0],
                        [15.0, 50.0],
                    ]
                ],
            },
            "query_type": "intersects",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["type"] == "FeatureCollection"


@pytest.mark.asyncio
async def test_export_gpkg_empty_dataset(test_client: AsyncClient) -> None:
    resp = await test_client.get("/api/v1/datasets/9999/export?format=gpkg")
    # empty dataset → export_service returns b"" → 200 empty body
    assert resp.status_code == 200
    assert "geopackage" in resp.headers["content-type"]
