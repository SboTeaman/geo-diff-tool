import geopandas as gpd
import pytest
from shapely.geometry import Point

from src.services.transform_service import apply_operations


def _make_gdf(**cols: list) -> gpd.GeoDataFrame:  # type: ignore[type-arg]
    data = {k: v for k, v in cols.items()}
    data["geometry"] = [Point(0, 0)] * len(next(iter(cols.values())))
    return gpd.GeoDataFrame(data, crs="EPSG:4326")


def test_rename_existing_column() -> None:
    gdf = _make_gdf(col1=[1, 2])
    result = apply_operations(gdf, [{"type": "rename", "from": "col1", "to": "renamed"}])
    assert "renamed" in result.columns
    assert "col1" not in result.columns


def test_rename_missing_column_is_noop() -> None:
    gdf = _make_gdf(col1=[1])
    result = apply_operations(gdf, [{"type": "rename", "from": "does_not_exist", "to": "x"}])
    assert "col1" in result.columns


def test_drop_existing_column() -> None:
    gdf = _make_gdf(col1=[1, 2], col2=["a", "b"])
    result = apply_operations(gdf, [{"type": "drop", "column": "col1"}])
    assert "col1" not in result.columns
    assert "col2" in result.columns


def test_drop_missing_column_is_noop() -> None:
    gdf = _make_gdf(col1=[1])
    result = apply_operations(gdf, [{"type": "drop", "column": "nonexistent"}])
    assert "col1" in result.columns


def test_cast_int_to_str() -> None:
    gdf = _make_gdf(val=[1, 2, 3])
    result = apply_operations(gdf, [{"type": "cast", "column": "val", "dtype": "str"}])
    assert result["val"].dtype == object


def test_cast_str_to_float() -> None:
    gdf = _make_gdf(val=["1.5", "2.5"])
    result = apply_operations(gdf, [{"type": "cast", "column": "val", "dtype": "float"}])
    assert result["val"].dtype == float


def test_cast_unsupported_dtype_raises() -> None:
    gdf = _make_gdf(val=[1])
    with pytest.raises(ValueError, match="Unsupported cast dtype"):
        apply_operations(gdf, [{"type": "cast", "column": "val", "dtype": "datetime64"}])


def test_cast_invalid_value_raises() -> None:
    gdf = _make_gdf(val=["not_a_number"])
    with pytest.raises((ValueError, TypeError)):
        apply_operations(gdf, [{"type": "cast", "column": "val", "dtype": "int"}])


def test_default_new_column() -> None:
    gdf = _make_gdf(col1=[1, 2])
    result = apply_operations(gdf, [{"type": "default", "column": "new_col", "value": 99}])
    assert "new_col" in result.columns
    assert list(result["new_col"]) == [99, 99]


def test_default_fills_na_in_existing_column() -> None:
    import pandas as pd

    gdf = _make_gdf(col1=[1.0, None])  # type: ignore[arg-type]
    gdf["col1"] = gdf["col1"].astype(object)
    gdf.loc[1, "col1"] = pd.NA
    result = apply_operations(gdf, [{"type": "default", "column": "col1", "value": 0}])
    assert result["col1"].iloc[0] == 1


def test_unknown_operation_is_ignored() -> None:
    gdf = _make_gdf(col1=[1])
    result = apply_operations(gdf, [{"type": "unknown_op", "column": "col1"}])
    assert "col1" in result.columns


def test_multiple_operations_applied_in_order() -> None:
    gdf = _make_gdf(col1=[1, 2], col2=["a", "b"])
    ops = [
        {"type": "rename", "from": "col1", "to": "id"},
        {"type": "drop", "column": "col2"},
    ]
    result = apply_operations(gdf, ops)
    assert "id" in result.columns
    assert "col2" not in result.columns
