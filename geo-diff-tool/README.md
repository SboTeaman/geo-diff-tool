# Geo Diff Tool

CLI tool for comparing GIS datasets, validating data quality, and generating change reports between versions.

## Stack

Python 3.11 · GeoPandas · Click · Fiona

## Setup

```bash
pip install -e .
```

## Usage

```bash
python run_diff.py --help
python run_diff.py diff dataset_v1.geojson dataset_v2.geojson
python run_diff.py validate dataset.geojson --rules validation_rules/
```

See [GEOSPATIAL_DIFF_TOOL_SPEC.md](../GEOSPATIAL_DIFF_TOOL_SPEC.md) for full specification.
