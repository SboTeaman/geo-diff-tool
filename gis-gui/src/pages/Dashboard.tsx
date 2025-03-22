import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type DatasetMeta } from "../api/client";

type Stats = {
  datasets: number;
  features: number;
  apiStatus: "ok" | "error" | "loading";
};

function StatCard({ label, value, color }: { label: string; value: string | number; color: string }) {
  return (
    <div className={`rounded-xl p-6 text-white shadow ${color}`}>
      <p className="text-sm opacity-80 font-medium">{label}</p>
      <p className="text-4xl font-bold mt-1">{value}</p>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats>({ datasets: 0, features: 0, apiStatus: "loading" });
  const [datasets, setDatasets] = useState<DatasetMeta[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.health(), api.datasets.list()])
      .then(([health, ds]) => {
        const features = ds.reduce((sum, d) => sum + (d.feature_count ?? 0), 0);
        setStats({
          datasets: ds.length,
          features,
          apiStatus: health.status === "ok" ? "ok" : "error",
        });
        setDatasets(ds.slice(0, 5));
      })
      .catch((e: Error) => {
        setStats((s) => ({ ...s, apiStatus: "error" }));
        setError(e.message);
      });
  }, []);

  const quickStart = [
    {
      title: "Geo Diff",
      desc: "Porównaj dwa pliki GeoJSON i zwizualizuj co się zmieniło — dodane, usunięte i zmodyfikowane obiekty.",
      action: "Uruchom demo →",
      to: "/diff",
      color: "border-blue-500",
      badge: "Przykład gotowy",
      badgeColor: "bg-blue-100 text-blue-700",
    },
    {
      title: "Mapa featurów",
      desc: "Zapytaj bazę o obiekty w wybranym obszarze i wyświetl je na mapie. Gotowe presety dla Warszawy.",
      action: "Otwórz mapę →",
      to: "/map",
      color: "border-emerald-500",
      badge: "Presety bbox",
      badgeColor: "bg-emerald-100 text-emerald-700",
    },
    {
      title: "Datasety",
      desc: "Importuj pliki GeoJSON / GPKG / SHP do PostGIS. Przeglądaj i eksportuj zapisane datasety.",
      action: "Zarządzaj →",
      to: "/datasets",
      color: "border-amber-500",
      badge: "Import & eksport",
      badgeColor: "bg-amber-100 text-amber-700",
    },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1 text-sm">Przegląd systemu GIS Pipeline</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          Błąd połączenia z API: {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Datasety" value={stats.datasets} color="bg-blue-600" />
        <StatCard label="Łączna liczba featurów" value={stats.features} color="bg-emerald-600" />
        <StatCard
          label="Status API"
          value={stats.apiStatus === "loading" ? "…" : stats.apiStatus === "ok" ? "OK" : "Błąd"}
          color={stats.apiStatus === "ok" ? "bg-green-600" : stats.apiStatus === "error" ? "bg-red-600" : "bg-gray-400"}
        />
      </div>

      <div>
        <h2 className="text-lg font-semibold text-gray-800 mb-3">Szybki start</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {quickStart.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className={`block bg-white rounded-xl border-l-4 border border-gray-200 ${item.color} p-5 shadow-sm hover:shadow-md transition-shadow`}
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                <h3 className="font-semibold text-gray-900">{item.title}</h3>
                <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${item.badgeColor}`}>
                  {item.badge}
                </span>
              </div>
              <p className="text-sm text-gray-500 mb-3">{item.desc}</p>
              <span className="text-sm font-medium text-blue-600">{item.action}</span>
            </Link>
          ))}
        </div>
      </div>

      {datasets.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-gray-800 mb-3">Ostatnie datasety</h2>
          <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-gray-100">
              <thead className="bg-gray-50">
                <tr>
                  {["ID", "Nazwa", "Format", "CRS", "Featurów", "Dodano"].map((h) => (
                    <th
                      key={h}
                      className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider"
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {datasets.map((d) => (
                  <tr key={d.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-3 text-sm text-gray-500">{d.id}</td>
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">{d.name}</td>
                    <td className="px-4 py-3 text-sm text-gray-500">{d.source_format}</td>
                    <td className="px-4 py-3 text-sm text-gray-500">{d.crs}</td>
                    <td className="px-4 py-3 text-sm text-gray-900">{d.feature_count}</td>
                    <td className="px-4 py-3 text-sm text-gray-400">
                      {new Date(d.created_at).toLocaleDateString("pl-PL")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
