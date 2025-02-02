import re

import geopandas as gpd

from src.logging_config import get_logger

logger = get_logger(__name__)

# Reject field names or values containing common SQL injection sequences
_SQL_INJECTION_PATTERN = re.compile(
    r"(--|;|/\*|\*/|xp_|exec\s|union\s|select\s|insert\s|drop\s|delete\s|update\s)",
    re.IGNORECASE,
)

SUPPORTED_OPERATIONS = {"cast", "default", "rename", "drop"}


def _assert_safe_field_name(name: str) -> None:
    if _SQL_INJECTION_PATTERN.search(name):
        raise ValueError(
            f"Field name contains forbidden SQL characters: '{name}'"
        )
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
        raise ValueError(f"Invalid field name: '{name}'")


def apply_operations(
    gdf: gpd.GeoDataFrame, operations: list[dict]  # type: ignore[type-arg]
) -> gpd.GeoDataFrame:
    for op in operations:
        op_type = op.get("type")
        if op_type not in SUPPORTED_OPERATIONS:
            logger.warning("Unknown operation ignored", op_type=op_type)
            continue

        if op_type == "rename":
            src = str(op.get("from", ""))
            dst = str(op.get("to", ""))
            _assert_safe_field_name(src)
            _assert_safe_field_name(dst)
            if src in gdf.columns:
                gdf = gdf.rename(columns={src: dst})
            else:
                logger.warning("Column to rename not found", column=src)

        elif op_type == "drop":
            col = str(op.get("column", ""))
            _assert_safe_field_name(col)
            if col in gdf.columns:
                gdf = gdf.drop(columns=[col])
            else:
                logger.warning("Column to drop not found", column=col)

        elif op_type == "cast":
            col = str(op.get("column", ""))
            target_type = str(op.get("dtype", "str"))
            _assert_safe_field_name(col)
            # Only allow safe pandas dtype strings
            allowed_dtypes = {"str", "int", "float", "bool", "int64", "float64"}
            if target_type not in allowed_dtypes:
                raise ValueError(f"Unsupported cast dtype: '{target_type}'")
            if col in gdf.columns:
                try:
                    gdf[col] = gdf[col].astype(target_type)
                except (ValueError, TypeError) as exc:
                    logger.error(
                        "Cast failed", column=col, dtype=target_type, error=str(exc)
                    )
                    raise

        elif op_type == "default":
            col = str(op.get("column", ""))
            value = op.get("value")
            _assert_safe_field_name(col)
            if col not in gdf.columns:
                gdf[col] = value
            else:
                gdf[col] = gdf[col].fillna(value)

    return gdf
