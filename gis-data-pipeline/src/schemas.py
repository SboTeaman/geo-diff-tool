from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, field_validator, model_validator


class FeatureGeoJSON(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int | None = None
    geometry: dict[str, Any]
    properties: dict[str, Any]

    model_config = {"from_attributes": True}


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[FeatureGeoJSON]
    total_count: int | None = None
    next_cursor: int | None = None


class DatasetMeta(BaseModel):
    id: int
    name: str
    source_format: str
    crs: str
    feature_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SpatialQueryInput(BaseModel):
    geometry: dict[str, Any]
    query_type: Literal["intersects", "contains", "within", "touches", "crosses"]


class BboxQuery(BaseModel):
    minx: float
    miny: float
    maxx: float
    maxy: float

    @model_validator(mode="after")
    def validate_bbox_order(self) -> "BboxQuery":
        if self.minx >= self.maxx:
            raise ValueError("minx must be less than maxx")
        if self.miny >= self.maxy:
            raise ValueError("miny must be less than maxy")
        return self

    @field_validator("minx", "maxx")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if not -180.0 <= v <= 180.0:
            raise ValueError("Longitude must be between -180 and 180")
        return v

    @field_validator("miny", "maxy")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if not -90.0 <= v <= 90.0:
            raise ValueError("Latitude must be between -90 and 90")
        return v


class ExportResponse(BaseModel):
    dataset_id: int
    format: str
    record_count: int
    data: bytes

    model_config = {"arbitrary_types_allowed": True}
