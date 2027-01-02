import { useEffect, useState } from "react";
import { IconSearch, IconUsers } from "../components/Icons";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

const FYP_ROLE_LABEL = {
  supervisor: "Supervisor",
  co_supervisor: "Co-supervisor",
};

function fypRoleLabel(row) {
  return FYP_ROLE_LABEL[row.instructor_type] || row.role || "—";
}

export default function FypFacultyPage() {
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .directory()
      .then((data) => {
        setRows(Array.isArray(data) ? data : []);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const query = search.trim().toLowerCase();
  const filtered = rows.filter((row) => {
    if (!query) return true;
    return (
      (row.name || "").toLowerCase().includes(query) ||
      (row.designation || "").toLowerCase().includes(query) ||
      fypRoleLabel(row).toLowerCase().includes(query) ||
      (row.area_of_interest || "").toLowerCase().includes(query) ||
      (row.email || "").toLowerCase().includes(query)
    );
  });

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#EEF4FB] border border-[#D4E2F3] px-2.5 py-0.5 text-[11px] font-semibold text-[#376DB2] mb-2">
          <IconUsers className="h-3.5 w-3.5" />
          FYP Faculty
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">FYP Faculty</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Read-only list of faculty with their FYP role, designation, and area of interest.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      <div className="relative max-w-md">
        <IconSearch className="h-4 w-4 text-[#9AA6B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          className="iq-input pl-10"
          placeholder="Search name, designation, FYP role, or area..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading FYP faculty...</div>
      ) : filtered.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">
          No FYP faculty records match your search.
        </div>
      ) : (
        <div className="iq-card overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-[#E4EAF1] text-xs uppercase tracking-wide text-[#738196]">
                <th className="px-4 py-3 font-semibold">Name</th>
                <th className="px-4 py-3 font-semibold">Designation</th>
                <th className="px-4 py-3 font-semibold">FYP Role</th>
                <th className="px-4 py-3 font-semibold">Area of Interest</th>
                <th className="px-4 py-3 font-semibold">Email</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E4EAF1]">
              {filtered.map((row) => (
                <tr key={row.id} className="align-top">
                  <td className="px-4 py-3 font-medium text-[#193452]">{row.name}</td>
                  <td className="px-4 py-3 text-xs text-[#243247]">{row.designation || "—"}</td>
                  <td className="px-4 py-3 text-xs text-[#243247]">{fypRoleLabel(row)}</td>
                  <td className="px-4 py-3 text-xs text-[#243247]">{row.area_of_interest || "—"}</td>
                  <td className="px-4 py-3 text-xs text-[#243247]">{row.email || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
