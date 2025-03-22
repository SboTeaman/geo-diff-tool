import { NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Datasets from "./pages/Datasets";
import MapView from "./pages/MapView";
import GeoDiff from "./pages/GeoDiff";

const navClass = ({ isActive }: { isActive: boolean }) =>
  `px-4 py-2 rounded-md text-sm font-medium transition-colors ${
    isActive
      ? "bg-blue-600 text-white"
      : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
  }`;

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-6">
          <span className="text-xl font-bold text-blue-700 select-none">
            GIS Tools
          </span>
          <nav className="flex gap-2">
            <NavLink to="/" end className={navClass}>
              Dashboard
            </NavLink>
            <NavLink to="/datasets" className={navClass}>
              Datasety
            </NavLink>
            <NavLink to="/map" className={navClass}>
              Mapa
            </NavLink>
            <NavLink to="/diff" className={navClass}>
              Geo Diff
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/datasets" element={<Datasets />} />
          <Route path="/map" element={<MapView />} />
          <Route path="/diff" element={<GeoDiff />} />
        </Routes>
      </main>
    </div>
  );
}
