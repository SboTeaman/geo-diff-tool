# GIS Data Pipeline

REST API for ingesting, processing, and querying geospatial data stored in PostgreSQL/PostGIS.

## Stack

Python 3.11 · FastAPI · SQLAlchemy (async) · PostgreSQL/PostGIS · Alembic · Docker

## Setup

```bash
cp .env.example .env
docker-compose up
```

## API

- `POST /import` — upload GeoJSON/Shapefile, store as dataset
- `GET /datasets` — list datasets
- `POST /query/spatial` — spatial query (intersects, contains, within)
- `GET /export/{dataset_id}` — export dataset as GeoJSON
