import { useCallback, useEffect, useRef, useState } from "react";
import { MapContainer, TileLayer, GeoJSON as LeafletGeoJSON } from "react-leaflet";
import type { Map as LeafletMap } from "leaflet";
import { api, type FeatureCollection } from "../api/client";

const DEFAULT_BBOX = { minx: 20.85, miny: 52.10, maxx: 21.27, maxy: 52.37 };

const PRESETS = [
  { label: "Warszawa", bbox: { minx: 20.85, miny: 52.10, maxx: 21.27, maxy: 52.37 } },
  { label: "Centrum Warszawy", bbox: { minx: 20.98, miny: 52.22, maxx: 21.05, maxy: 52.26 } },
  { label: "Kraków", bbox: { minx: 19.85, miny: 49.98, maxx: 20.12, maxy: 50.12 } },
  { label: "Cała Polska", bbox: { minx: 14.1, miny: 49.0, maxx: 24.2, maxy: 54.9 } },
];

export default function MapView() {
  const [bbox, setBbox] = useState(DEFAULT_BBOX);
  const [result, setResult] = useState<FeatureCollection | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mapRef = useRef<LeafletMap | null>(null);

  const search = useCallback(async (overrideBbox?: typeof DEFAULT_BBOX) => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.features.bbox(overrideBbox ?? bbox);
      setResult(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [bbox]);

  const applyPreset = (preset: typeof PRESETS[number]) => {
    setBbox(preset.bbox);
    search(preset.bbox);
  };

  useEffect(() => { search(DEFAULT_BBOX); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const geoJsonData = result
    ? {
        type: "FeatureCollection" as const,
        features: result.features.map((f) => ({
          type: "Feature" as const,
          id: f.id,
          geometry: f.geometry,
          properties: f.properties,
        })),
      }
    : null;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Mapa featurów</h1>
        <p className="text-gray-500 text-sm mt-1">Zapytanie przestrzenne po bounding box</p>
      </div>

      <div className="flex gap-2 flex-wrap">
        {PRESETS.map((p) => (
          <button
            key={p.label}
            onClick={() => applyPreset(p)}
            disabled={loading}
            className="px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-lg hover:border-blue-500 hover:text-blue-600 transition-colors disabled:opacity-50"
          >
            {p.label}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
          {(["minx", "miny", "maxx", "maxy"] as const).map((key) => (
            <label key={key} className="flex flex-col gap-1">
              <span className="text-xs font-medium text-gray-500 uppercase">{key}</span>
              <input
                type="number"
                step="0.01"
                value={bbox[key]}
                onChange={(e) => setBbox((b) => ({ ...b, [key]: parseFloat(e.target.value) }))}
                className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </label>
          ))}
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => search()}
            disabled={loading}
            className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {loading ? "Szukam…" : "Wyszukaj featurów"}
          </button>
          {result && (
            <span className="text-sm text-gray-500">
              Znaleziono: <strong>{result.features.length}</strong> featurów
              {result.next_cursor != null && " (więcej dostępnych)"}
            </span>
          )}
        </div>
        {error && (
          <div className="mt-3 bg-red-50 border border-red-200 text-red-700 rounded px-3 py-2 text-sm">
            {error}
          </div>
        )}
      </div>

      <div className="rounded-xl overflow-hidden border border-gray-200 shadow-sm" style={{ height: "520px" }}>
        <MapContainer
          center={[52, 19]}
          zoom={6}
          style={{ height: "100%", width: "100%" }}
          ref={mapRef}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {geoJsonData && (
            <LeafletGeoJSON
              key={JSON.stringify(geoJsonData).slice(0, 60)}
              data={geoJsonData}
              onEachFeature={(feature, layer) => {
                const props = feature.properties as Record<string, unknown>;
                const content = Object.entries(props)
                  .slice(0, 8)
                  .map(([k, v]) => `<b>${k}</b>: ${String(v)}`)
                  .join("<br/>");
                layer.bindPopup(content || "Brak właściwości");
              }}
              style={() => ({
                color: "#2563eb",
                weight: 2,
                fillOpacity: 0.2,
                fillColor: "#3b82f6",
              })}
            />
          )}
        </MapContainer>
      </div>
    </div>
  );
}
