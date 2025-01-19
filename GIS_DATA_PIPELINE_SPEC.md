# GIS Data Pipeline Generator — Specyfikacja Techniczna

## 📋 Przegląd Projektu

**Cel:** System przetwarzający dane geoprzestrzenne (GIS), transformujący je i przechowujący w PostgreSQL z REST API do queryowania.

**Stack:** Python 3.11+ | FastAPI | PostgreSQL + PostGIS | GeoPandas | SQLAlchemy | Alembic | Docker

**Audience:** Senior Python Engineer apply'jący do Rublon

---

## 🎯 Wymagania Funkcjonalne (FR)

### FR1: Wczytywanie Danych Geoprzestrzennych
- **Obsługiwane formaty:** Shapefile, GeoJSON, GeoPackage, CSV z kolumnami geometrycznymi
- **Validacja:** Sprawdzenie poprawności geometrii (SRID, type, validity check)
- **Import:** CLI command `pipeline load --source <path> --format <format> --crs <EPSG:4326>`
- **Batch processing:** Obsługa dużych plików (>1GB) w chunks (chunk size konfigurowalny, domyślnie 5 000 features); plik nigdy nie jest ładowany w całości do pamięci
- **Error handling:** Logowanie błędów per-feature z możliwością skipping invalid rows (`--skip-invalid`)

### FR2: Transformacja Danych
- **Geometryczne operacje:**
  - Reprojekcja (EPSG conversions)
  - Simplification (Douglas-Peucker algorithm)
  - Buffer/intersection/union operations
  - Z-order normalizacja
- **Atrybutowe operacje:**
  - Walidacja typów kolumn
  - Null-value handling rules
  - Custom field mappings via deklaratywny config (YAML/JSON) — **nie raw SQL**:
    ```yaml
    # operations.yaml
    field_mappings:
      - source: "obszar_m2"
        target: "area_sqm"
        cast: float
      - source: "nazwa"
        target: "name"
        cast: string
        default: "unknown"
    ```
    Dozwolone operacje: `cast`, `default`, `rename`, `drop`. Żadne wyrażenia SQL nie są akceptowane od użytkownika.
- **CLI:** `pipeline transform --source <dataset> --operations <operations.yaml>`

### FR3: Przechowywanie w PostgreSQL + PostGIS
- **Geometry column:** Typ `geometry(Geometry, 4326)` (PostGIS) — SRID 4326 (WGS84) jako canonical storage; dane w innych CRS są reprojectowane na etapie importu
- **Schema:** Automatyczne tworzenie tabeli z Alembic migrations; down-migrations wymagane dla każdej zmiany schematu
- **Indexes:**
  - GIST index na kolumnie geometrycznej
  - BTREE index na ID i datach
  - Custom indexes wg. performance profiling
- **Partitioning:** Dla tabel >100M rows — partycjonowanie po `import_date` (RANGE partitioning by month); strategia dokumentowana w ARCHITECTURE.md
- **Versioning:** Metadata table z timestamp, source, version info

### FR4: REST API do Queryowania

**Autentykacja:** Wszystkie endpointy wymagają API key (header `X-API-Key`) — wymagane przed deploymentem na jakiekolwiek środowisko inne niż lokalne dev. JWT dla write operacji jeśli multi-user scope (post-MVP).

**GET /api/v1/features**
- Query parametry: `bbox=minx,miny,maxx,maxy` | `geom_type=polygon` | `limit=100`
- Filtrowanie po atrybutach: whitelist dozwolonych kolumn filtrowalnych zdefiniowana w konfiguracji (`FILTERABLE_COLUMNS`); kolumny spoza whitelisty są ignorowane z WARNING w logach
- Output: GeoJSON FeatureCollection
- Pagination: cursor-based (efficiency)

**POST /api/v1/features/spatial-query**
- Input: GeoJSON geometry
- Query types: `intersects`, `contains`, `within`, `touches`, `crosses`
- Output: Matching features z distance metrics

**GET /api/v1/datasets**
- List dostępnych datasets z metadata (source, crs, feature count, last update)

**GET /api/v1/datasets/{id}/export**
- Wymaga autentykacji (API key)
- Export w formacie: `geojson` | `shapefile` | `geopackage`
- Compression: gzip support
- Rate limit: 10 export requests/hour per API key (zapobieganie data harvesting)

### FR5: Testowanie i Validacja
- Unit tests: Pokrycie >80% ścieżek biznesowych
- Integration tests: Z test PostgreSQL database (Docker Compose)
- GIS-specific tests: Geometry validation, CRS conversions, spatial predicates
- Performance benchmarks: Import time <100ms per 1000 features (bez network I/O, na lokalnej DB)

### FR6: CI/CD Pipeline
- GitHub Actions workflow:
  - `pytest` z coverage report (fail if <80%)
  - `flake8` + `black` formatting check
  - `mypy` type checking
  - Docker build + push do registry
  - Auto-deploy to staging — credentials zarządzane przez GitHub Actions Secrets (nie hardcode); staging używa oddzielnej DB i API key

---

## ⚙️ Wymagania Niefunkcjonalne (NFR)

### NFR1: Wydajność
- **Import:** <100ms per 1000 features (bez network I/O, lokalny PostgreSQL)
- **API response time:** <200ms dla bbox queries (z GIST index)
- **Spatial joins:** <5s dla 1M features
- **Memory usage:** <2GB dla processing 100M rows (chunked streaming)

### NFR2: Skalowalność
- **Vertical:** PostgreSQL connection pooling (pgbouncer lub SQLAlchemy pool)
- **Horizontal:** Stateless API design — multiple instances za load balancerem (Redis cache opcjonalny, poza scope MVP)
- **Data:** PostGIS RANGE partitioning dla tables >100M rows (po `import_date`)
- **Async:** FastAPI async handlers dla I/O operations

### NFR3: Bezpieczeństwo (patrz sekcja poniżej)

### NFR4: Czytelność Kodu
- **Style:** PEP 8 + Black formatting
- **Docstrings:** Google format (3-5 linijek per function)
- **Type hints:** Strict (mypy --strict)
- **Comments:** ONLY dla "why", nie "what"

### NFR5: Maintainability
- **Max file size:** 500 lines
- **Modular structure:** Separation of concerns (models, services, api)
- **No premature abstraction:** 3 copies = OK, unless genuine pattern
- **Testing:** Tests live in `/tests`, fixtures in `conftest.py`

### NFR6: Dokumentacja
- **README:** Setup, quick start, API examples
- **API docs:** Auto-generated via FastAPI (Swagger na `/docs`)
- **Architecture:** Single `ARCHITECTURE.md` (decyzje dot. partycjonowania, autentykacji, geometry type)

---

## 🔒 Wymagania Bezpieczeństwa

### SEC1: Input Validation
- **GIS inputs:** Strict geometry validation + limit złożoności (>100 000 wierzchołków → odrzucenie):
  ```python
  from shapely.geometry import shape
  from shapely.validation import make_valid

  geom = shape(input_geom)
  if not geom.is_valid:
      geom = make_valid(geom)
  ```
- **SQL injection prevention:**
  - **NEVER** raw SQL strings z danymi użytkownika
  - SQLAlchemy ORM dla wszystkich operacji na danych
  - Nazwy kolumn do filtrowania wyłącznie z whitelisty (`FILTERABLE_COLUMNS`) — nigdy interpolowane z query params
- **File upload:** Whitelist formatów, max file size **2GB** (obsługiwane strumieniowo w chunkach), weryfikacja magic bytes, geometry complexity limit

### SEC2: Database Security
- **Connection:** Credentials wyłącznie przez zmienne środowiskowe (`.env` + `python-dotenv`); `.env` w `.gitignore`
- **Secrets:** Never commit `.env` lub credentials
- **Least privilege:** DB user z minimalnymi uprawnieniami (SELECT/INSERT/UPDATE na tabelach danych; brak DROP, CREATE dla runtime user)
- **Prepared statements:** Enabled by default w SQLAlchemy

### SEC3: API Security
- **Rate limiting:** 100 requests/minute per IP (FastAPI limiter); 10 export requests/hour per API key
- **Authentication:** API key wymagany dla wszystkich endpointów przed deploymentem poza localhost; JWT dla write operacji w przyszłości
- **CORS:** Restrict do known origins (lista w konfiguracji)
- **Input size limits:** Max request body 10MB
- **Output encoding:** JSON escaping handled by FastAPI

### SEC4: Data Privacy
- **PII protection:** Never log coordinates bez zgody (dane GIS mogą zawierać wrażliwe lokalizacje)
- **Audit trail:** Log who/when accessed sensitive datasets (future)
- **Data retention:** Implement cleanup policies dla starych importów

### SEC5: Error Handling
- **No sensitive errors to clients:** Catch exceptions, log details server-side, return generic messages:
  ```python
  try:
      result = process_geometry(geom)
  except Exception as e:
      logger.error(f"Geometry processing failed", exc_info=True)
      raise HTTPException(status_code=500, detail="Processing failed")
  ```
- **Logging levels:** DEBUG tylko w dev, INFO/WARNING w prod

### SEC6: Dependency Management
- **Freeze versions:** `requirements.txt` z dokładnymi wersjami
- **Regular audits:** `pip-audit` w CI/CD — build fails jeśli CVE severity ≥ HIGH
- **No external package execution:** Review dependencies przed dodaniem

---

## 📁 Project Structure

```
rublon-gis-pipeline/
├── src/
│   ├── models.py              # SQLAlchemy models (geometry col: geometry(Geometry,4326))
│   ├── schemas.py             # Pydantic schemas
│   ├── api/
│   │   ├── routes.py          # FastAPI routes
│   │   └── dependencies.py    # Dependency injection (auth, db session)
│   ├── services/
│   │   ├── import_service.py  # GIS import logic (chunked streaming)
│   │   ├── transform_service.py  # Field mapping DSL execution
│   │   └── query_service.py
│   ├── database.py            # DB connection & session mgmt
│   ├── config.py              # Settings (Pydantic): FILTERABLE_COLUMNS, auth config
│   └── logging_config.py      # Structured logging
├── tests/
│   ├── conftest.py            # Fixtures (test DB, sample GeoJSON)
│   ├── test_import.py
│   ├── test_api.py
│   ├── test_security.py
│   └── fixtures/              # Test data (GeoJSON, Shapefiles)
├── migrations/                # Alembic migrations (up + down dla każdej)
├── .github/workflows/
│   └── ci.yml                 # GitHub Actions
├── docker-compose.yml         # PostgreSQL + PostGIS dla dev
├── Dockerfile                 # Reproducible build
├── requirements.txt           # Pinned dependencies
├── pyproject.toml             # Tool configs (pytest, mypy, black)
├── README.md                  # Setup & usage
└── ARCHITECTURE.md            # High-level design decisions
```

---

## 🧪 Test Strategy

### Unit Tests
```python
def test_geometry_reprojection():
    expected = Point(1_113_194.9, 0.0)  # EPSG:3857 equivalent of (10, 0) WGS84
    result = transform_crs(Point(10.0, 0.0), "EPSG:4326", "EPSG:3857")
    assert result.distance(expected) < 1.0  # tolerancja 1m

def test_invalid_geometry_rejection():
    with pytest.raises(ValidationError):
        validate_geometry(invalid_poly)

def test_field_mapping_cast():
    config = {"source": "obszar_m2", "target": "area_sqm", "cast": "float"}
    result = apply_field_mapping({"obszar_m2": "123.4"}, config)
    assert result["area_sqm"] == 123.4

def test_field_mapping_rejects_sql_expression():
    config = {"source": "x; DROP TABLE features--", "target": "y", "cast": "float"}
    with pytest.raises(ValidationError, match="invalid field name"):
        apply_field_mapping({}, config)
```

### Integration Tests
```python
def test_full_import_pipeline(db_session, test_shapefile):
    import_shapefile(test_shapefile, db_session)
    result = client.get(
        "/api/v1/features?limit=1",
        headers={"X-API-Key": TEST_API_KEY}
    )
    assert result.status_code == 200
    assert result.json()["type"] == "FeatureCollection"

def test_export_requires_auth():
    result = client.get("/api/v1/datasets/1/export")
    assert result.status_code == 401
```

### Security Tests
```python
def test_sql_injection_in_bbox_rejected():
    result = client.get(
        "/api/v1/features?bbox=1,1,1;DROP TABLE features--",
        headers={"X-API-Key": TEST_API_KEY}
    )
    # Nieprawidłowy bbox (3 wartości zamiast 4) → 400 Bad Request
    assert result.status_code == 400

def test_unknown_filter_column_ignored():
    result = client.get(
        "/api/v1/features?unknown_col=value",
        headers={"X-API-Key": TEST_API_KEY}
    )
    assert result.status_code == 200  # ignoruje nieznany param, nie crasha

def test_rate_limiting():
    for _ in range(101):
        result = client.get(
            "/api/v1/datasets",
            headers={"X-API-Key": TEST_API_KEY}
        )
    assert result.status_code == 429
```

### Performance Benchmarks
- Run via: `pytest --benchmark-only`
- Track: import time per 1000 features, bbox query latency, memory usage podczas importu

---

## 🔄 Development Workflow

1. **Setup (Linux/macOS):**
   ```bash
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   docker-compose up -d  # PostgreSQL + PostGIS
   alembic upgrade head
   ```

   **Setup (Windows PowerShell):**
   ```powershell
   python -m venv venv; .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   docker-compose up -d
   alembic upgrade head
   ```

2. **Run locally:**
   ```bash
   uvicorn src.api.routes:app --reload
   pytest --cov=src
   black . && flake8 . && mypy src/
   ```

3. **Commit:**
   - Branch: `feature/xxx` or `fix/xxx`
   - Pre-commit hooks: auto-format, type-check
   - PR: Requires CI pass + 1 approval

---

## ✅ Definition of Done

- [ ] All FR met
- [ ] >80% test coverage (CI fails if below)
- [ ] All security checks passed (SEC1-6)
- [ ] Code follows style guide (PEP 8 + Black)
- [ ] Type hints on all public functions (mypy --strict)
- [ ] API key auth działa na wszystkich endpointach
- [ ] CI/CD green (staging deploy z GitHub Secrets)
- [ ] README updated
- [ ] No hard-coded secrets
- [ ] Alembic down-migrations dla każdej zmiany schematu
