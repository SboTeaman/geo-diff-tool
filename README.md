# Rublon — GIS Data Tooling

A collection of geospatial data tools built with Python, FastAPI, and React.

## Projects

### gis-data-pipeline
REST API for processing and storing GIS data in PostgreSQL with Alembic migrations.
See [GIS_DATA_PIPELINE_SPEC.md](GIS_DATA_PIPELINE_SPEC.md) for full specification.

**Stack:** Python 3.11 · FastAPI · PostgreSQL/PostGIS · Alembic · Docker

```bash
cd gis-data-pipeline
cp .env.example .env
docker-compose up
```

### geo-diff-tool
CLI tool for comparing GIS datasets, validating data quality, and generating change reports.
See [GEOSPATIAL_DIFF_TOOL_SPEC.md](GEOSPATIAL_DIFF_TOOL_SPEC.md) for full specification.

**Stack:** Python 3.11 · GeoPandas · Click

```bash
cd geo-diff-tool
pip install -e .
python run_diff.py --help
```

### gis-gui
React frontend for visualising and interacting with GIS data.

**Stack:** React 18 · TypeScript · Vite · Tailwind CSS

```bash
cd gis-gui
npm install
npm run dev
```

## License

MIT
