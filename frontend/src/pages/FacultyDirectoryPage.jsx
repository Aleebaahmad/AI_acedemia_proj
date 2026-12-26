import { useEffect, useState } from "react";
import { IconSearch } from "../components/Icons";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

const TYPE_LABEL = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

export default function FacultyDirectoryPage() {
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .directory()
      .then((data) => {
        setRows(data);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const filtered = rows.filter((f) => {
    const q = search.toLowerCase();
    return (
      f.name.toLowerCase().includes(q) ||
      (f.designation || "").toLowerCase().includes(q) ||
      (f.area_of_interest || "").toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Faculty Directory</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Departmental supervisors, co-supervisors, HOD assignments, and research areas of interest.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      <div className="relative max-w-md">
        <IconSearch className="h-4 w-4 text-[#9AA6B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          className="iq-input pl-10"
          placeholder="Search name, designation, or research area..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading faculty directory...</div>
      ) : filtered.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">
          No faculty records found. An administrator can run the faculty directory seed script to populate official faculty listings.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((f) => (
            <article key={f.id} className="iq-card p-5 space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-sm font-bold text-[#193452]">{f.name}</h2>
                  <p className="text-xs text-[#738196]">{f.designation || f.role}</p>
                </div>
                <StatusPill status={f.role === "hod" ? "HOD" : (TYPE_LABEL[f.instructor_type] || f.instructor_type || "Faculty")} />
              </div>
              {f.area_of_interest && (
                <p className="text-xs text-[#5B6B82] leading-relaxed">{f.area_of_interest}</p>
              )}
              <div className="pt-2 border-t border-[#E4EAF1] text-[11px] text-[#738196]">
                {f.email ? f.email : f.has_email ? "Verified institutional email on file" : "Email pending admin setup"}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
