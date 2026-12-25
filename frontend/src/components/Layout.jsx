import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const BASE_NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/invoices", label: "Student Invoice" },
  { to: "/projects", label: "Research Projects" },
  { to: "/analyze", label: "Idea Analyzer" },
  { to: "/papers", label: "Paper Analysis" },
  { to: "/reports", label: "Reports" },
  { to: "/feedback", label: "Feedback" },
];

export default function Layout() {
  const { user, authConfig, supabaseConfig, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [logoutConfirmOpen, setLogoutConfirmOpen] = useState(false);
  const navigate = useNavigate();
  const role = (user?.role || "").trim().toLowerCase();
  const approverRole = role === "hod" || role === "instructor";
  const elevatedRole = ["coordinator", "administrator", "admin"].includes(role);
  const navItems = approverRole
    ? [
        { to: "/dashboard", label: "Dashboard" },
        { to: "/approvals", label: "Approval Requests" },
      ]
    : [
        ...BASE_NAV_ITEMS,
        ...(elevatedRole ? [{ to: "/batch", label: "Batch Duplication" }] : []),
        ...(role === "administrator" || role === "admin"
          ? [{ to: "/admin", label: "User & Roles" }]
          : []),
      ];

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* Mobile Header */}
      <header className="md:hidden flex items-center justify-between border-b border-slate-800 bg-slate-900 px-4 py-3">
        <NavLink to="/" className="text-lg font-bold text-blue-400">
          AcademiaIQ
        </NavLink>
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          {mobileOpen ? "Close" : "Menu"}
        </button>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileOpen ? "block" : "hidden"
        } md:flex md:w-64 md:flex-col md:justify-between border-b md:border-b-0 md:border-r border-slate-800 bg-slate-900/95 p-5`}
      >
        <div>
          <NavLink to="/" className="hidden md:block">
            <div className="text-2xl font-bold tracking-tight text-blue-400">AcademiaIQ</div>
            <div className="mt-1 text-xs text-slate-400">
              Research Novelty &amp; Duplication Studio
            </div>
          </NavLink>

          <nav className="mt-6 flex flex-col gap-1.5">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `rounded-lg px-3.5 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-blue-600/20 text-blue-300 border border-blue-500/30"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white border border-transparent"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="mt-8 space-y-3 border-t border-slate-800 pt-4">
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
            <div className="font-semibold text-slate-200 truncate">{user?.full_name}</div>
            <div className="text-slate-400 truncate">{user?.email}</div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                DB: {authConfig?.database_backend || "connecting"}
              </span>
              <span
                className={`rounded px-2 py-0.5 text-[11px] ${
                  supabaseConfig.enabled
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "bg-amber-500/15 text-amber-300"
                }`}
              >
                {supabaseConfig.enabled ? "Supabase Auth" : "Local JWT Auth"}
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setLogoutConfirmOpen(true)}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 transition-colors cursor-pointer"
          >
            Sign Out
          </button>
        </div>
      </aside>

      {logoutConfirmOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 px-4" role="dialog" aria-modal="true" aria-labelledby="logout-title">
          <div className="w-full max-w-sm rounded-xl border border-slate-700 bg-slate-900 p-5 shadow-2xl">
            <h2 id="logout-title" className="text-lg font-semibold text-white">Confirm sign out</h2>
            <p className="mt-2 text-sm text-slate-400">End this session and return to the sign-in screen?</p>
            <div className="mt-5 flex justify-end gap-3">
              <button type="button" onClick={() => setLogoutConfirmOpen(false)} className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-200 hover:bg-slate-800">Cancel</button>
              <button type="button" onClick={handleLogout} className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-500">Sign Out</button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
        <div className="mx-auto max-w-6xl">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
