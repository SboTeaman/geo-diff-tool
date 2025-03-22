import { useEffect, useRef, useState } from "react";
import { MapContainer, TileLayer, GeoJSON as LeafletGeoJSON } from "react-leaflet";
import { api, type DiffResult } from "../api/client";

type MatchBy = "id" | "attribute" | "spatial";

function FileDropZone({
  label,
  file,
  onFile,
}: {
  label: string;
  file: File | null;
  onFile: (f: File) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  return (
    <div
      onClick={() => ref.current?.click()}
      className="flex flex-col items-center justify-center border-2 border-dashed border-gray-300 rounded-xl p-8 cursor-pointer hover:border-blue-400 hover:bg-blue-50 transition-colors"
    >
      <input
        ref={ref}
        type="file"
        accept=".geojson,.json"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onFile(f);
        }}
      />
      <svg className="w-8 h-8 text-gray-400 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16v1a2 2 0 002 2h12a2 2 0 002-2v-1M12 12V4m0 0l-3 3m3-3l3 3" />
      </svg>
      <p className="text-sm font-medium text-gray-600">{label}</p>
      {file ? (
        <p className="text-xs text-blue-600 mt-1 font-medium">{file.name}</p>
      ) : (
        <p className="text-xs text-gray-400 mt-1">Kliknij lub przeciągnij plik</p>
      )}
    </div>
  );
}

function SummaryBadges({ summary }: { summary: DiffResult["summary"] }) {
  const items = [
    { label: "Dodane", value: summary.added, color: "bg-green-100 text-green-800" },
    { label: "Usunięte", value: summary.removed, color: "bg-red-100 text-red-800" },
    { label: "Zmodyfikowane", value: summary.modified, color: "bg-amber-100 text-amber-800" },
    { label: "Niezmienione", value: summary.unchanged, color: "bg-gray-100 text-gray-600" },
  ];
  return (
    <div className="flex flex-wrap gap-3">
      {items.map((item) => (
        <span key={item.label} className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium ${item.color}`}>
          {item.label}: <strong>{item.value}</strong>
        </span>
      ))}
    </div>
  );
}

function buildGeoJsonLayers(result: DiffResult) {
  const toFeature = (f: { geometry: GeoJSON.Geometry; properties: Record<string, unknown>; id: number }, color: string, status: string) => ({
    type: "Feature" as const,
    geometry: f.geometry,
    properties: { ...f.properties, _diff_status: status, _diff_color: color },
  });

  return {
    added: {
      type: "FeatureCollection" as const,
      features: result.added.map((f) => toFeature(f, "#16a34a", "added")),
    },
    removed: {
      type: "FeatureCollection" as const,
      features: result.removed.map((f) => toFeature(f, "#dc2626", "removed")),
    },
    modified: {
      type: "FeatureCollection" as const,
      features: result.modified.map((m) => toFeature(m.after, "#d97706", "modified")),
    },
  };
}

const EXAMPLES = [
  {
    id: "parki",
    label: "Parki Warszawy",
    desc: "Aktualizacja rejestru parków — nowe obiekty, zmiany powierzchni",
    tag: "Urbanistyka",
    tagColor: "bg-green-100 text-green-700",
    fileA: "parki_v1.geojson",
    fileB: "parki_v2.geojson",
    matchBy: "attribute" as MatchBy,
  },
  {
    id: "budynki",
    label: "Zmiany zabudowy",
    desc: "Rozbiórka kamienicy, rozbudowa biurowca, nowe osiedle",
    tag: "Geodezja",
    tagColor: "bg-blue-100 text-blue-700",
    fileA: "budynki_v1.geojson",
    fileB: "budynki_v2.geojson",
    matchBy: "attribute" as MatchBy,
  },
  {
    id: "dzialki",
    label: "Podział działek",
    desc: "Podział ewidencyjny działki 12/4 na dwie, zmiana przeznaczenia terenu",
    tag: "Nieruchomości",
    tagColor: "bg-amber-100 text-amber-700",
    fileA: "dzialki_v1.geojson",
    fileB: "dzialki_v2.geojson",
    matchBy: "attribute" as MatchBy,
  },
  {
    id: "infrastruktura",
    label: "Infrastruktura komunalna",
    desc: "Modernizacja latarni LED, wymiana hydrantów, aktualizacja stanu słupów",
    tag: "Samorząd",
    tagColor: "bg-purple-100 text-purple-700",
    fileA: "infrastruktura_v1.geojson",
    fileB: "infrastruktura_v2.geojson",
    matchBy: "attribute" as MatchBy,
  },
];

async function fetchExampleFile(name: string): Promise<File> {
  const res = await fetch(`/examples/${name}`);
  const blob = await res.blob();
  return new File([blob], name, { type: "application/geo+json" });
}

export default function GeoDiff() {
  const [fileA, setFileA] = useState<File | null>(null);
  const [fileB, setFileB] = useState<File | null>(null);
  const [matchBy, setMatchBy] = useState<MatchBy>("attribute");
  const [loading, setLoading] = useState(false);
  const [activeExample, setActiveExample] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DiffResult | null>(null);

  const loadExample = async (ex: typeof EXAMPLES[number]) => {
    setLoading(true);
    setActiveExample(ex.id);
    setError(null);
    setResult(null);
    try {
      const [a, b] = await Promise.all([
        fetchExampleFile(ex.fileA),
        fetchExampleFile(ex.fileB),
      ]);
      setFileA(a);
      setFileB(b);
      setMatchBy(ex.matchBy);
      const res = await api.diff(a, b, ex.matchBy);
      setResult(res);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const runDiff = async () => {
    if (!fileA || !fileB) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.diff(fileA, fileB, matchBy);
      setResult(res);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadExample(EXAMPLES[0]); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const layers = result ? buildGeoJsonLayers(result) : null;

  const styleFor = (color: string) => () => ({
    color,
    weight: 2.5,
    fillOpacity: 0.25,
    fillColor: color,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Geo Diff</h1>
        <p className="text-gray-500 text-sm mt-1">Porównaj dwa pliki GeoJSON i zwizualizuj różnice</p>
      </div>

      <div>
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Gotowe przykłady — kliknij aby uruchomić</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {EXAMPLES.map((ex) => (
            <button
              key={ex.id}
              onClick={() => loadExample(ex)}
              disabled={loading}
              className={`text-left p-3 rounded-xl border transition-all disabled:opacity-50 ${
                activeExample === ex.id
                  ? "border-blue-500 bg-blue-50 shadow-md"
                  : "border-gray-200 bg-white hover:border-blue-400 hover:shadow-sm"
              }`}
            >
              <div className="flex items-center justify-between gap-1 mb-1">
                <span className="text-sm font-semibold text-gray-900 leading-tight">{ex.label}</span>
                {activeExample === ex.id && loading ? (
                  <span className="text-xs text-blue-500">…</span>
                ) : activeExample === ex.id ? (
                  <span className="text-blue-500">✓</span>
                ) : null}
              </div>
              <p className="text-xs text-gray-500 leading-snug mb-2">{ex.desc}</p>
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${ex.tagColor}`}>{ex.tag}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <FileDropZone label="Plik A (oryginał)" file={fileA} onFile={setFileA} />
          <FileDropZone label="Plik B (nowa wersja)" file={fileB} onFile={setFileB} />
        </div>

        <div className="flex items-center gap-4 flex-wrap">
          <label className="flex items-center gap-2 text-sm text-gray-700">
            <span className="font-medium">Dopasowanie:</span>
            <select
              value={matchBy}
              onChange={(e) => setMatchBy(e.target.value as MatchBy)}
              className="border border-gray-300 rounded-md px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="attribute">attribute</option>
              <option value="id">id</option>
              <option value="spatial">spatial</option>
            </select>
          </label>
          <button
            onClick={runDiff}
            disabled={!fileA || !fileB || loading}
            className="px-5 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {loading ? "Analizuję…" : "Uruchom diff"}
          </button>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
            {error}
          </div>
        )}
      </div>

      {result && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
            <h2 className="text-sm font-semibold text-gray-700 mb-3">Podsumowanie</h2>
            <SummaryBadges summary={result.summary} />
          </div>

          <div className="flex gap-3 text-xs flex-wrap">
            {[
              { label: "Dodane", color: "#16a34a" },
              { label: "Usunięte", color: "#dc2626" },
              { label: "Zmodyfikowane", color: "#d97706" },
            ].map(({ label, color }) => (
              <span key={label} className="flex items-center gap-1.5">
                <span className="inline-block w-3 h-3 rounded-sm" style={{ backgroundColor: color }} />
                {label}
              </span>
            ))}
          </div>

          <div className="rounded-xl overflow-hidden border border-gray-200 shadow-sm" style={{ height: "480px" }}>
            <MapContainer center={[52, 19]} zoom={6} style={{ height: "100%", width: "100%" }}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {layers && (
                <>
                  {layers.added.features.length > 0 && (
                    <LeafletGeoJSON
                      key="added"
                      data={layers.added}
                      style={styleFor("#16a34a")}
                      onEachFeature={(f, layer) =>
                        layer.bindPopup(`<b>DODANE</b><br/>${JSON.stringify(f.properties, null, 2).slice(0, 300)}`)
                      }
                    />
                  )}
                  {layers.removed.features.length > 0 && (
                    <LeafletGeoJSON
                      key="removed"
                      data={layers.removed}
                      style={styleFor("#dc2626")}
                      onEachFeature={(f, layer) =>
                        layer.bindPopup(`<b>USUNIĘTE</b><br/>${JSON.stringify(f.properties, null, 2).slice(0, 300)}`)
                      }
                    />
                  )}
                  {layers.modified.features.length > 0 && (
                    <LeafletGeoJSON
                      key="modified"
                      data={layers.modified}
                      style={styleFor("#d97706")}
                      onEachFeature={(f, layer) =>
                        layer.bindPopup(`<b>ZMODYFIKOWANE</b><br/>${JSON.stringify(f.properties, null, 2).slice(0, 300)}`)
                      }
                    />
                  )}
                </>
              )}
            </MapContainer>
          </div>

          {result.modified.length > 0 && (
            <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
              <h2 className="text-sm font-semibold text-gray-700 mb-3">
                Zmodyfikowane featurów ({result.modified.length})
              </h2>
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {result.modified.slice(0, 20).map((m, i) => (
                  <div key={i} className="text-xs bg-amber-50 border border-amber-100 rounded p-3">
                    <span className="font-semibold text-amber-800">Zmienione pola: </span>
                    <span className="text-amber-700">{m.changed_fields.join(", ")}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
