const API_KEY = import.meta.env.VITE_API_KEY ?? "rublon-dev-api-key-12345";
const BASE = "";

function headers(extra?: HeadersInit): Headers {
  const h = new Headers(extra);
  h.set("x-api-key", API_KEY);
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: headers(init?.headers),
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status}: ${text}`);
  }
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) {
    return res.json() as Promise<T>;
  }
  return res.blob() as unknown as Promise<T>;
}

async function fetchBlob(path: string): Promise<Blob> {
  const res = await fetch(`${BASE}${path}`, { headers: headers() });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status}: ${text}`);
  }
  return res.blob();
}

export type DatasetMeta = {
  id: number;
  name: string;
  source_format: string;
  crs: string;
  feature_count: number;
  created_at: string;
  updated_at: string;
};

export type FeatureGeoJSON = {
  id: number;
  geometry: GeoJSON.Geometry;
  properties: Record<string, unknown>;
};

export type FeatureCollection = {
  type: "FeatureCollection";
  features: FeatureGeoJSON[];
  next_cursor: number | null;
};

export type DiffSummary = {
  added: number;
  removed: number;
  modified: number;
  unchanged: number;
};

export type DiffResult = {
  summary: DiffSummary;
  added: FeatureGeoJSON[];
  removed: FeatureGeoJSON[];
  modified: { before: FeatureGeoJSON; after: FeatureGeoJSON; changed_fields: string[] }[];
};

export const api = {
  datasets: {
    list: () => request<DatasetMeta[]>("/api/v1/datasets"),
    export: (id: number, fmt: "geojson" | "gpkg") =>
      fetchBlob(`/api/v1/datasets/${id}/export?format=${fmt}`),
    import: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return request<{ dataset_id: number; feature_count: number }>(
        "/api/v1/import",
        { method: "POST", body: fd }
      );
    },
  },

  features: {
    bbox: (params: {
      minx: number;
      miny: number;
      maxx: number;
      maxy: number;
      limit?: number;
      cursor?: number;
    }) => {
      const q = new URLSearchParams({
        minx: String(params.minx),
        miny: String(params.miny),
        maxx: String(params.maxx),
        maxy: String(params.maxy),
        limit: String(params.limit ?? 500),
        ...(params.cursor != null ? { cursor: String(params.cursor) } : {}),
      });
      return request<FeatureCollection>(`/api/v1/features?${q}`);
    },
  },

  diff: (fileA: File, fileB: File, matchBy: string = "attribute") => {
    const fd = new FormData();
    fd.append("file_a", fileA);
    fd.append("file_b", fileB);
    const q = new URLSearchParams({ match_by: matchBy });
    return request<DiffResult>(`/api/v1/diff?${q}`, { method: "POST", body: fd });
  },

  health: () => request<{ status: string }>("/health"),
};
