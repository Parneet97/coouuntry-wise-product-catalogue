import { ReactNode } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AppShell } from "./components/layout/AppShell";
import { Spinner } from "./components/ui";
import { homeFor, useAuth } from "./lib/auth";
import type { Role } from "./lib/types";
import Availability from "./pages/admin/Availability";
import Products from "./pages/admin/Products";
import Requests from "./pages/admin/Requests";
import CountryCatalogue from "./pages/country/Catalogue";
import MyRequests from "./pages/country/MyRequests";
import Login from "./pages/Login";
import PublicCatalogue from "./pages/PublicCatalogue";

/** UI guard only (for navigation); the API enforces every role check itself. */
function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { user, ready } = useAuth();
  const location = useLocation();
  if (!ready) return <div className="grid min-h-screen place-items-center"><Spinner className="h-6 w-6" /></div>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (user.role !== role) return <Navigate to={homeFor(user)} replace />;
  return <AppShell>{children}</AppShell>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<PublicCatalogue />} />
      <Route path="/login" element={<Login />} />
      <Route path="/admin" element={<Navigate to="/admin/requests" replace />} />
      <Route path="/admin/requests" element={<RequireRole role="super_admin"><Requests /></RequireRole>} />
      <Route path="/admin/products" element={<RequireRole role="super_admin"><Products /></RequireRole>} />
      <Route path="/admin/availability" element={<RequireRole role="super_admin"><Availability /></RequireRole>} />
      <Route path="/country" element={<Navigate to="/country/catalogue" replace />} />
      <Route path="/country/catalogue" element={<RequireRole role="country_admin"><CountryCatalogue /></RequireRole>} />
      <Route path="/country/requests" element={<RequireRole role="country_admin"><MyRequests /></RequireRole>} />
      <Route path="*" element={
        <div className="grid min-h-screen place-items-center px-6 text-center">
          <div>
            <p className="text-sm font-medium text-brand-700">404</p>
            <h1 className="mt-2 text-2xl font-semibold">Page not found</h1>
            <Link to="/" className="mt-6 inline-block text-sm font-medium text-brand-700 hover:underline">Back to the catalogue</Link>
          </div>
        </div>
      } />
    </Routes>
  );
}
