"""
Demo: automatyczny pipeline importu i diff dla danych o parkach Warszawy.
Uruchom: python pipeline_demo.py
Wymaga: pip install httpx
"""

import io
import sys
import httpx
import json
from pathlib import Path

# Force UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

API = "http://localhost:8090"
KEY = "rublon-dev-api-key-12345"
HEADERS = {"x-api-key": KEY}

HERE = Path(__file__).parent


def import_file(path: Path) -> dict:
    with open(path, "rb") as f:
        r = httpx.post(f"{API}/api/v1/import", headers=HEADERS, files={"file": (path.name, f)})
    r.raise_for_status()
    return r.json()


def list_datasets() -> list:
    r = httpx.get(f"{API}/api/v1/datasets", headers=HEADERS)
    r.raise_for_status()
    return r.json()


def query_bbox(minx, miny, maxx, maxy) -> dict:
    params = {"minx": minx, "miny": miny, "maxx": maxx, "maxy": maxy}
    r = httpx.get(f"{API}/api/v1/features", headers=HEADERS, params=params)
    r.raise_for_status()
    return r.json()


def run_diff(path_a: Path, path_b: Path, match_by: str = "attribute") -> dict:
    with open(path_a, "rb") as fa, open(path_b, "rb") as fb:
        r = httpx.post(
            f"{API}/api/v1/diff",
            headers=HEADERS,
            params={"match_by": match_by},
            files={"file_a": (path_a.name, fa), "file_b": (path_b.name, fb)},
        )
    r.raise_for_status()
    return r.json()


def export_dataset(dataset_id: int, fmt: str = "geojson") -> bytes:
    r = httpx.get(f"{API}/api/v1/datasets/{dataset_id}/export", headers=HEADERS, params={"format": fmt})
    r.raise_for_status()
    return r.content


# ── Sprawdź połączenie ──────────────────────────────────────────────────
print("=" * 60)
print("GIS Pipeline Demo")
print("=" * 60)

health = httpx.get(f"{API}/health").json()
print(f"\n[1] Status API: {health['status']}")

# ── Import datasetów ────────────────────────────────────────────────────
print("\n[2] Import danych...")

res1 = import_file(HERE / "parki_v1.geojson")
print(f"    Parki v1 → dataset_id={res1['dataset_id']}, featurów={res1['feature_count']}")

res2 = import_file(HERE / "dzielnice_warszawa.geojson")
print(f"    Dzielnice → dataset_id={res2['dataset_id']}, featurów={res2['feature_count']}")

res3 = import_file(HERE / "stacje_metro.geojson")
print(f"    Metro → dataset_id={res3['dataset_id']}, featurów={res3['feature_count']}")

# ── Lista datasetów ─────────────────────────────────────────────────────
print("\n[3] Wszystkie datasety w bazie:")
for ds in list_datasets():
    print(f"    #{ds['id']:2d}  {ds['name']:<35} {ds['feature_count']:>5} featurów  ({ds['source_format']})")

# ── Zapytanie przestrzenne ──────────────────────────────────────────────
print("\n[4] Obiekty w centrum Warszawy (bbox Śródmieście):")
fc = query_bbox(minx=20.98, miny=52.22, maxx=21.05, maxy=52.26)
print(f"    Znaleziono: {len(fc['features'])} featurów")
for f in fc["features"]:
    props = f["properties"]
    name = props.get("name", "–")
    print(f"    · {name}")

# ── Diff ────────────────────────────────────────────────────────────────
print("\n[5] Diff: parki_v1 vs parki_v2")
diff = run_diff(HERE / "parki_v1.geojson", HERE / "parki_v2.geojson")
s = diff["summary"]
print(f"    Dodane:       {s['added']}")
print(f"    Usunięte:     {s['removed']}")
print(f"    Zmodyfikowane:{s['modified']}")
print(f"    Niezmienione: {s['unchanged']}")

if diff["added"]:
    print("    Nowe obiekty:")
    for f in diff["added"]:
        print(f"      + {f['properties'].get('name', '?')}")

if diff["removed"]:
    print("    Usunięte obiekty:")
    for f in diff["removed"]:
        print(f"      - {f['properties'].get('name', '?')}")

if diff["modified"]:
    print("    Zmodyfikowane obiekty:")
    for m in diff["modified"]:
        name = m["after"]["properties"].get("name", "?")
        print(f"      ~ {name}: {', '.join(m['changed_fields'])}")

# ── Eksport ─────────────────────────────────────────────────────────────
print("\n[6] Eksport datasetu #1 do GeoJSON...")
data = export_dataset(res1["dataset_id"], "geojson")
out = HERE / "eksport_parki.geojson"
out.write_bytes(data)
print(f"    Zapisano: {out} ({len(data)} bajtów)")

print("\n✓ Demo zakończone pomyślnie!")
print("=" * 60)
