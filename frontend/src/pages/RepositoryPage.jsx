import { useEffect, useState } from "react";
import { IconArchive, IconSearch } from "../components/Icons";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { repositoryApi } from "../services/api";

export default function RepositoryPage() {
  const [filters, setFilters] = useState({ q: "", domain: "", academic_year: "", department: "", technology: "" });
  const [data, setData] = useState({ records: [], total: 0, filters: { domains: [], years: [], departments: [] } });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const runSearch = (nextFilters = filters) => {
    setLoading(true);
    repositoryApi
      .search(nextFilters)
      .then((res) => {
        setData(res);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    runSearch();
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    runSearch(filters);
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#EEF4FB] border border-[#D4E2F3] px-2.5 py-0.5 text-[11px] font-semibold text-[#376DB2] mb-2">
          <IconArchive className="h-3.5 w-3.5" />
          Departmental &amp; Imported Corpus
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Previous FYP Repository</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Search permitted previous FYP projects, your own submissions, and imported scholarly records.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      <form onSubmit={handleSubmit} className="iq-card p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="md:col-span-2 relative">
            <IconSearch className="h-4 w-4 text-[#9AA6B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              className="iq-input pl-10"
              placeholder="Search title, abstract, keywords..."
              value={filters.q}
              onChange={(e) => setFilters({ ...filters, q: e.target.value })}
            />
          </div>
          <input
            type="text"
            className="iq-input"
            placeholder="Technology (e.g., React, ResNet)"
            value={filters.technology}
            onChange={(e) => setFilters({ ...filters, technology: e.target.value })}
          />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <select className="iq-input" value={filters.domain} onChange={(e) => setFilters({ ...filters, domain: e.target.value })}>
            <option value="">All Domains</option>
            {(data.filters?.domains || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
          <select className="iq-input" value={filters.academic_year} onChange={(e) => setFilters({ ...filters, academic_year: e.target.value })}>
            <option value="">All Years</option>
            {(data.filters?.years || []).map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
          <select className="iq-input" value={filters.department} onChange={(e) => setFilters({ ...filters, department: e.target.value })}>
            <option value="">All Departments</option>
            {(data.filters?.departments || []).map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
          <button type="submit" className="iq-btn-primary">Apply Filters</button>
        </div>
      </form>

      <div className="flex items-center justify-between text-xs text-[#738196]">
        <span>Showing <strong className="text-[#193452]">{data.total}</strong> record(s)</span>
        <span>Access scope: {(data.access_scope || "public_and_own_records").replace(/_/g, " ")}</span>
      </div>

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Searching repository...</div>
      ) : data.records.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">
          No repository records matched your filters.
        </div>
      ) : (
        <div className="space-y-3">
          {data.records.map((rec) => (
            <article key={rec.id} className="iq-card p-5 space-y-2">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-[#193452]">{rec.title}</h2>
                  <div className="mt-0.5 text-xs text-[#738196]">
                    {rec.domain} &middot; {rec.department} &middot; {rec.academic_year || "N/A"}
                  </div>
                </div>
                <StatusPill status={rec.record_type} />
              </div>
              {rec.abstract && <p className="text-xs leading-relaxed text-[#5B6B82]">{rec.abstract}</p>}
              {rec.keywords && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {rec.keywords.split(",").map((kw) => kw.trim()).filter(Boolean).slice(0, 6).map((kw) => (
                    <span key={kw} className="rounded-md bg-[#F7F9FC] border border-[#E4EAF1] px-2 py-0.5 text-[11px] text-[#243247]">
                      {kw}
                    </span>
                  ))}
                </div>
              )}
              {rec.url && (
                <a href={rec.url} target="_blank" rel="noreferrer" className="inline-block text-xs font-semibold text-[#376DB2] hover:underline pt-1">
                  View external publication &rarr;
                </a>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
