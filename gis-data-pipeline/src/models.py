from datetime import datetime

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    source_format: Mapped[str] = mapped_column(String(50))
    crs: Mapped[str] = mapped_column(String(50))
    feature_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        default=func.now(), onupdate=func.now()
    )

    features: Mapped[list["Feature"]] = relationship(
        "Feature", back_populates="dataset", lazy="noload"
    )


class Feature(Base):
    __tablename__ = "features"

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id"), index=True
    )
    geom: Mapped[WKBElement] = mapped_column(Geometry("GEOMETRY", srid=4326))
    properties: Mapped[dict] = mapped_column(JSONB)
    import_date: Mapped[datetime] = mapped_column(
        index=True, default=func.now()
    )

    dataset: Mapped["Dataset"] = relationship(
        "Dataset", back_populates="features"
    )
