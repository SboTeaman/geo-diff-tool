# Geospatial Data Diff & Validation Tool — Specyfikacja Techniczna

## 📋 Przegląd Projektu

**Cel:** Narzędzie CLI do porównywania zbiorów danych GIS, walidacji jakości i generowania raportów zmian między wersjami.

**Stack:** Python 3.11+ | Click (CLI) | GeoPandas | GDAL≥3.6 | Shapely≥2.0 | Folium | Pytest | PostgreSQL (optional) | GitLab CI

**Audience:** Senior Python Engineer apply'jący do Rublon z focus na data validation expertise

---

## 🎯 Wymagania Funkcjonalne (FR)

### FR1: Porównywanie Geometrii
- **Input:** 2 pliki GIS (różne formaty: Shapefile, GeoJSON, GeoPackage)
- **Feature matching strategy:** Features są dopasowywane według klucza określonego flagą `--match-by`:
  - `--match-by id` (domyślnie): pole `id` lub `fid` musi istnieć w obu zbiorach
  - `--match-by attribute <col>`: dopasowanie po wartości wybranej kolumny atrybutu
  - `--match-by spatial`: dopasowanie przestrzenne — feature z v1 → najbliższy centroid w v2 (wymaga unikalnych geometrii)
  - Jeśli klucz nie jest podany lub nie jest unikalny: błąd z opisem konfliktu
- **Operacje:**
  - Geometry type changes (Point → Polygon etc.)
  - Coordinate changes (vertex comparisons)
  - CRS mismatches detection
  - Topology changes (holes added/removed, self-intersections)
  - Spatial extent changes (bounds comparison)
- **Output:** Detailed report: added/removed/modified geometries with diff visualization
- **Tolerance:** Configurable geometry tolerance (e.g., 0.001 degrees = ~111m)

### FR2: Porównywanie Atrybutów
- **Operations:**
  - Column-level diffs (added/removed/renamed columns)
  - Type changes (string → int)
  - NULL value analysis
  - Value changes per row (side-by-side comparison)
  - Statistics changes (min/max/avg for numeric columns)
- **Output:** Summary table + detailed per-row diffs for changed records
- **Filters:** `--compare-columns col1,col2` to focus on specific attributes

### FR3: Walidacja Jakości Danych
**Geometry validation:**
- Self-intersections detection
- Invalid coordinates (NaN, Inf)
- Out-of-bounds coordinates
- Topology errors (e.g., holes outside rings)
- Geometry complexity limit: odrzucenie geometrii z >100 000 wierzchołków (ochrona przed geometry bombs)
- CRS validation (EPSG codes)

**Attribute validation:**
- NULL percentage per column
- Type consistency
- Range checks (e.g., latitude -90..90)
- Uniqueness constraints
- Foreign key integrity (if linked datasets)

**Output:** Validation report with severity levels (ERROR, WARNING, INFO)

### FR4: Spatial Quality Metrics
- **Coverage analysis:** Union area, gaps, overlaps
- **Topology report:**
  - Duplicate geometries
  - Slivers (very small polygons)
  - Adjacency issues (adjacent polygons should share edges)
- **Completeness:** Missing features in expected areas
- **Accuracy:** Comparison with reference dataset (if provided)

### FR5: CLI Commands

```bash
# Compare two datasets (match by feature ID)
geo-diff compare \
  --source1 dataset_v1.shp \
  --source2 dataset_v2.shp \
  --output report.json \
  --format json \
  --tolerance 0.001 \
  --match-by id

# Compare with coordinate anonymization for sensitive data
geo-diff compare \
  --source1 dataset_v1.shp \
  --source2 dataset_v2.shp \
  --output report.json \
  --anonymize-coords

# Validate single dataset
geo-diff validate \
  --source data.geojson \
  --rules validation_rules.yaml \
  --output validation_report.html

# Merge reports from batch processing
# Merge łączy raporty addytywnie: sumuje statystyki, deduplikuje feature IDs
geo-diff merge-reports \
  --reports report1.json report2.json \
  --output combined_report.json

# Generate summary statistics grouped by attribute (without full diff)
# Stats nie porównuje geometrii — liczy agregaty per-group dla każdego datasetu
geo-diff stats \
  --source1 v1.gpkg \
  --source2 v2.gpkg \
  --group-by region \
  --output stats_report.json
```

### FR6: Report Generation
- **Formats:** JSON, CSV, HTML (with visualizations), YAML
- **HTML report:** Interactive map (Folium) z zaznaczonymi diff highlights + tabela statystyk
- **CSV export:** Per-row change log (feature_id, change_type, geometry_wkt_v1, geometry_wkt_v2)
- **JSON API:** Machine-readable format for automation

### FR7: Testing & CI/CD
- **Łączne pokrycie:** >85% mierzone przez `pytest-cov` na całym `src/`
  - Unit tests: logika walidacji, algorytmy diff, reportery
  - Integration tests: CLI end-to-end, realne pliki GIS
  - Security tests: path traversal, file size limits, geometry complexity limits
- Performance tests: Benchmark na 100K+ features (pytest-benchmark)
- GitLab CI: Auto-test, coverage report, build artifacts

---

## ⚙️ Wymagania Niefunkcjonalne (NFR)

### NFR1: Wydajność
- **Benchmark targets (hardware: 8-core CPU, 16GB RAM, SSD, geometrie typu Polygon z ~50 wierzchołkami):**
  - 100K features: diff <2s
  - 1M features: diff <10s
  - 10M features: diff <60s (wymaga spatial chunking + streamingu)
- **Memory efficiency:** Streaming processing — plik nie jest ładowany w całości do pamięci
- **Diff algorithm:** Spatial indexing (R-tree via Shapely STRtree) dla fast feature lookup

### NFR2: Skalowalność
- **File size:** Support datasets up to 10GB przez chunked streaming
- **Chunked processing:** Chunk size konfigurowalny (`--chunk-size`, domyślnie 10 000 features)
- **Parallel processing:** Multi-threading dla niezależnych zadań (geometry vs attribute validation)
- **Optional DB backend:** PostgreSQL + PostGIS dla bardzo dużych datasetów

### NFR3: Bezpieczeństwo (patrz sekcja poniżej)

### NFR4: Czytelność Kodu
- **Style:** PEP 8 + Black formatting
- **Module size:** Max 300 lines per file
- **Functions:** Single responsibility, <50 lines each
- **Docstrings:** Google format, technical and concise
- **Type hints:** Full coverage, mypy --strict
- **Comments:** Only for non-obvious logic (algorithms, edge cases)

### NFR5: Maintainability
- **No copy-paste:** Reusable functions for validation, diff logic
- **Configuration:** YAML schema for validation rules (extensible)
- **Testing:** Comprehensive test suite with fixtures
- **Documentation:** README + architecture overview

### NFR6: Usability
- **Error messages:** Clear, actionable (not stack traces)
- **Help text:** Detailed `--help` for each command
- **Progress indicators:** Spinner dla operacji >5s (rich lub click.progressbar)
- **Verbose mode:** `--verbose` for debugging

---

## 🔒 Wymagania Bezpieczeństwa

### SEC1: Input Validation
- **File type whitelist:** Only GIS formats (shp, geojson, gpkg, gml, etc.) — walidacja przez rozszerzenie i magic bytes
- **File size limits:** Max 10GB per file (sprawdzone przed otwarciem)
- **Path validation:** Ochrona przed path traversal — wykrycie i odrzucenie ścieżek zawierających `..` segmenty; ścieżki bezwzględne do plików poza projektem są dozwolone (CLI musi obsługiwać pliki z całego systemu):
  ```python
  from pathlib import Path

  def validate_input_path(user_input: str) -> Path:
      path = Path(user_input)
      # Odrzuć ścieżki z traversal segmentami przed normalizacją
      if ".." in path.parts:
          raise ValueError("Path traversal not allowed")
      resolved = path.resolve()
      if not resolved.exists():
          raise FileNotFoundError(f"File not found: {resolved.name}")
      return resolved
  ```
- **Geometry complexity limit:** Geometrie z >100 000 wierzchołków są odrzucane jako potencjalne geometry bombs:
  ```python
  def validate_geometry_complexity(geom) -> None:
      if geom.geom_type in ("Polygon", "MultiPolygon"):
          vertex_count = sum(len(ring.coords) for ring in _iter_rings(geom))
          if vertex_count > 100_000:
              raise ValidationError(
                  f"Geometry too complex ({vertex_count} vertices). Max: 100 000."
              )
  ```
- **Geometry repair:** Nieprawidłowe geometrie naprawiane przez `make_valid`, operacja logowana jako WARNING:
  ```python
  from shapely.validation import make_valid
  if not geom.is_valid:
      geom = make_valid(geom)
      logger.warning("Geometry was repaired via make_valid")
  ```

### SEC2: Output Safety
- **Anonymizacja współrzędnych:** Flaga `--anonymize-coords` zastępuje oryginalne współrzędne centroidem feature'a zaokrąglonym do 2 miejsc po przecinku — dla danych wrażliwych lokalizacyjnie
- **File permissions:** Output files readable only by user (mode 0600)
- **Temp file cleanup:** Use `tempfile.TemporaryDirectory()` jako context manager — automatyczny cleanup bez `/tmp` hardcode

### SEC3: Dependency Security
- **Frozen versions:** `requirements.txt` z dokładnymi wersjami (pip freeze)
- **Minimalne wersje systemowe:** GDAL≥3.6 zainstalowany przez system/conda (nie pip wheel) — wersja dokumentowana w README; `requirements.txt` nie pinuje GDAL wheel żeby nie kolidował z systemowym
- **Regular audits:** `pip-audit` w CI/CD — build fails jeśli CVE severity ≥ HIGH
- **No unsafe deserialization:** Zakaz pickle dla danych zewnętrznych

### SEC4: Error Handling
- **Safe error messages:** Błędy wewnętrzne logowane z pełnym traceback, użytkownik widzi tylko ogólny komunikat:
  ```python
  try:
      data = load_dataset(source)
  except Exception as e:
      logger.error("Failed to load dataset", exc_info=True)
      click.echo("Error: Unable to load file. Check format and permissions.", err=True)
      sys.exit(1)
  ```
- **Logging:** Structured logging (JSON format) via `structlog` lub `logging` z JSONFormatter

### SEC5: Data Privacy
- **PII handling:** Współrzędne GIS mogą ujawniać wrażliwe lokalizacje — domyślnie logowane tylko agregaty, nigdy indywidualne geometrie
- **No data collection:** Narzędzie nie wysyła żadnych danych (brak telemetrii, brak phone-home)

### SEC6: CLI Security
- **Argument injection:** Click framework parsuje argumenty bezpiecznie (brak shell interpolacji)
- **Command execution:** Zakaz `subprocess` z `shell=True`
- **Environment variables:** Credentials DB (opcjonalny backend) wyłącznie przez zmienne środowiskowe, nigdy hardcode

---

## 📁 Project Structure

```
geo-diff-tool/
├── src/
│   ├── cli.py                  # Click CLI entry point
│   ├── commands/
│   │   ├── compare.py          # Compare logic
│   │   ├── validate.py         # Validation logic
│   │   ├── stats.py            # Per-group statistics (no full diff)
│   │   └── merge.py            # Merge reports (additive, dedup by feature ID)
│   ├── validators/
│   │   ├── geometry_validator.py
│   │   ├── attribute_validator.py
│   │   └── topology_validator.py
│   ├── differ/
│   │   ├── geometry_differ.py  # Geometry diff algorithm
│   │   ├── attribute_differ.py
│   │   ├── matcher.py          # Feature matching strategies (by ID / attribute / spatial)
│   │   └── spatial_index.py    # R-tree (STRtree) for performance
│   ├── reporters/
│   │   ├── json_reporter.py
│   │   ├── html_reporter.py    # Folium-based interactive map
│   │   ├── csv_reporter.py
│   │   └── base_reporter.py
│   ├── models.py               # Data models (DiffResult, ValidationError, etc.)
│   ├── config.py               # Configuration (validation rules)
│   ├── logger.py               # Structured logging
│   └── exceptions.py           # Custom exceptions
├── tests/
│   ├── conftest.py             # Pytest fixtures
│   ├── test_cli.py             # CLI integration tests
│   ├── test_geometry_differ.py
│   ├── test_matcher.py         # Feature matching strategies
│   ├── test_validators.py
│   ├── test_reporters.py
│   ├── test_security.py
│   ├── benchmarks/
│   │   └── bench_performance.py
│   └── fixtures/               # Test datasets
│       ├── sample_v1.geojson
│       └── sample_v2.geojson
├── validation_rules/
│   └── default_rules.yaml      # Default validation rules
├── .gitlab-ci.yml              # GitLab CI pipeline
├── Dockerfile                  # Reproducible build z systemowym GDAL
├── requirements.txt            # Dependencies (bez GDAL wheel)
├── pyproject.toml              # Tool config (pytest, mypy, black, coverage)
├── setup.py                    # Package setup
├── README.md                   # Usage guide
└── ARCHITECTURE.md             # Design decisions
```

---

## 🧪 Test Strategy

Łączne docelowe pokrycie: **>85%** mierzone przez `pytest --cov=src`.
Poniższe kategorie opisują rozkład testów, nie oddzielne miary pokrycia.

### Unit Tests
```python
# tests/test_geometry_differ.py
def test_polygon_self_intersection_detection():
    polygon = create_self_intersecting_polygon()
    errors = validate_geometry(polygon)
    assert any(e.type == "SELF_INTERSECTION" for e in errors)

def test_coordinate_tolerance():
    p1 = Point(10.0, 20.0)
    p2 = Point(10.0001, 20.0)
    diff = geometry_differ.compare(p1, p2, tolerance=0.001)
    assert diff.is_same

def test_crs_conversion_in_diff():
    geom1 = load_geometry(source1)  # WGS84
    geom2 = load_geometry(source2)  # Web Mercator
    diff = geometry_differ.compare(geom1, geom2)
    assert diff.crs_aligned
```

### Integration Tests
```python
# tests/test_cli.py
def test_full_compare_workflow(tmp_path, sample_v1, sample_v2):
    output = tmp_path / "report.json"
    result = runner.invoke(
        cli_group,
        ["compare", "--source1", str(sample_v1), "--source2", str(sample_v2),
         "--output", str(output), "--match-by", "id"]
    )
    assert result.exit_code == 0
    assert output.exists()
    report = json.loads(output.read_text())
    assert report["statistics"]["added"] >= 0

def test_validation_report_generation(tmp_path, bad_data_geojson):
    output = tmp_path / "validation_report.html"
    result = runner.invoke(
        validate_cmd,
        ["--source", str(bad_data_geojson), "--output", str(output)]
    )
    assert result.exit_code == 0
    assert output.exists()
    assert "<html" in output.read_text().lower()
```

### Security Tests
```python
def test_path_traversal_prevention():
    result = runner.invoke(compare_cmd, ["--source1", "../../../etc/passwd"])
    assert result.exit_code != 0
    assert "path traversal" in result.output.lower()

def test_large_file_rejection(monkeypatch):
    monkeypatch.setattr("os.path.getsize", lambda _: 11 * 1024**3)  # 11GB
    result = runner.invoke(compare_cmd, ["--source1", "big.geojson"])
    assert result.exit_code != 0
    assert "file too large" in result.output.lower()

def test_geometry_bomb_rejection():
    # Geometria z >100 000 wierzchołkami
    bomb = Polygon([(i * 0.00001, i * 0.00001) for i in range(100_001)])
    with pytest.raises(ValidationError, match="too complex"):
        validate_geometry_complexity(bomb)
```

### Performance Benchmarks
```python
# tests/benchmarks/bench_performance.py
def test_bench_compare_100k_features(benchmark):
    result = benchmark(geometry_differ.compare, data_100k["geom1"], data_100k["geom2"])
    assert result.is_complete

def test_bench_memory_100k(tmp_path):
    import tracemalloc
    tracemalloc.start()
    run_compare(data_100k_path, data_100k_v2_path)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert peak < 1 * 1024**3  # <1GB RAM
```

---

## 🔄 Development Workflow

1. **Setup (Linux/macOS):**
   ```bash
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   pip install -e .
   ```

   **Setup (Windows PowerShell):**
   ```powershell
   python -m venv venv; .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   pip install -e .
   ```

2. **Run CLI locally:**
   ```bash
   geo-diff compare --source1 test1.geojson --source2 test2.geojson --output report.json --match-by id
   geo-diff validate --source data.geojson --output validation_report.html
   pytest --cov=src --cov-report=term-missing -v
   ```

3. **Commit:**
   - Branch: `feature/xxx` or `fix/xxx`
   - GitLab CI: Test, coverage check (fail if <85%), performance benchmark
   - Merge: Requires CI pass + code review

---

## ✅ Definition of Done

- [ ] All FR implemented and tested
- [ ] >85% test coverage (coverage report in CI; build fails if below)
- [ ] All security checks passed (SEC1-6)
- [ ] Performance benchmarks meet targets (annotated hardware)
- [ ] Code follows PEP 8 + Black
- [ ] Type hints complete (mypy --strict)
- [ ] All CLI commands have `--help`
- [ ] README with examples
- [ ] No hard-coded secrets
- [ ] GitLab CI green

---

## 📊 Example Output

### Compare Report (JSON)
```json
{
  "timestamp": "2024-05-18T10:30:00Z",
  "source1": "dataset_v1.shp",
  "source2": "dataset_v2.shp",
  "match_strategy": "id",
  "statistics": {
    "total_features_v1": 1250,
    "total_features_v2": 1305,
    "added": 75,
    "removed": 20,
    "modified": 45,
    "unchanged": 1185
  },
  "geometry_changes": {
    "type_changes": [
      {"id": 42, "from": "Point", "to": "MultiPoint"}
    ],
    "coordinate_changes": 45,
    "crs_issues": 0
  },
  "attribute_changes": {
    "column_changes": {
      "added": ["new_attr"],
      "removed": [],
      "renamed": []
    },
    "value_changes": 45
  },
  "quality_metrics": {
    "self_intersections": 0,
    "invalid_geometries": 2,
    "null_percentage": {"name": 0.5, "value": 3.2}
  }
}
```

### Validation Report (HTML)
- Interactive Folium map z zaznaczonymi lokalizacjami błędów
- Statistics table: liczba błędów wg severity (ERROR/WARNING/INFO)
- CSV export: per-feature issue log (feature_id, error_type, severity, description)
