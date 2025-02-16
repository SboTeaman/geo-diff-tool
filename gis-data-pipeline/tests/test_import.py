import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from src.services.import_service import (
    MAX_VERTICES,
    _count_vertices,
    _validate_file_size,
    _validate_path,
)


@pytest.mark.asyncio
async def test_import_geojson_chunks(
    sample_geojson_path: Path, test_db_session: AsyncMock
) -> None:
    from src.services.import_service import import_file

    # Mock the DB session so we don't need a real PostGIS instance
    mock_db = AsyncMock()
    mock_db.flush = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.add_all = MagicMock()

    mock_dataset = MagicMock()
    mock_dataset.id = 1
    mock_dataset.feature_count = 0

    mock_result = MagicMock()
    mock_result.scalar_one.return_value = mock_dataset
    mock_db.execute = AsyncMock(return_value=mock_result)

    with patch("src.services.import_service.from_shape", return_value=MagicMock()):
        dataset = await import_file(
            path=sample_geojson_path,
            dataset_name="Test Dataset",
            crs="EPSG:4326",
            db=mock_db,
            chunk_size=2,  # small chunk to test chunking logic
        )

    assert dataset is not None
    assert mock_db.flush.called


def test_path_traversal_rejected() -> None:
    with pytest.raises(ValueError, match="Suspicious path|Path traversal|traversal"):
        _validate_path(Path("../../../etc/passwd"))


def test_path_traversal_with_base_dir() -> None:
    base = Path("/safe/dir")
    with pytest.raises(ValueError, match="Path traversal"):
        _validate_path(Path("/etc/passwd"), base_dir=base)


def test_unsupported_format_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported file format"):
        _validate_path(Path("data.csv"))


def test_file_too_large_rejected(tmp_path: Path) -> None:
    large_file = tmp_path / "big.geojson"
    large_file.write_bytes(b"x")

    with patch("src.services.import_service.settings") as mock_settings:
        mock_settings.MAX_FILE_SIZE_BYTES = 0
        with pytest.raises(ValueError, match="exceeds limit"):
            _validate_file_size(large_file)


def test_geometry_complexity_limit() -> None:
    # Build a polygon with many vertices
    import math

    n = MAX_VERTICES + 1
    coords = [
        (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]
    coords.append(coords[0])  # close ring
    complex_poly = Polygon(coords)

    count = _count_vertices(complex_poly)
    assert count > MAX_VERTICES


def test_count_vertices_simple_polygon() -> None:
    poly = Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])
    count = _count_vertices(poly)
    assert count == 5


def test_count_vertices_point() -> None:
    pt = Point(1.0, 2.0)
    count = _count_vertices(pt)
    assert count == 1
