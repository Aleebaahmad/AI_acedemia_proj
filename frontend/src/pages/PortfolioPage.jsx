import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { IconAward } from "../components/Icons";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { portfolioApi } from "../services/api";

export default function PortfolioPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    portfolioApi
      .get()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading portfolio...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">My Academic Portfolio</h1>
          <p className="mt-1 text-sm text-[#738196]">Your personal summary of FYPs, analyses, domains, and generated research reports.</p>
        </div>
        <Link to="/settings" className="iq-btn-secondary">Edit Profile</Link>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {data && (
        <>
          <section className="iq-card p-6 flex flex-wrap items-start gap-5">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#193452] text-white">
              <IconAward className="h-7 w-7 text-[#5ED4C6]" />
            </div>
            <div className="space-y-1 flex-1 min-w-[200px]">
              <h2 className="text-xl font-bold text-[#193452]">{data.profile.full_name}</h2>
              <p className="text-xs text-[#738196]">
                {data.profile.institution || "University"} {data.profile.department ? `· ${data.profile.department}` : ""} &middot; {data.profile.email}
              </p>
              {data.profile.bio && <p className="text-sm text-[#243247] pt-2">{data.profile.bio}</p>}
              {data.profile.research_interests && (
                <div className="flex flex-wrap gap-1.5 pt-2">
                  {data.profile.research_interests.split(",").map((i) => i.trim()).filter(Boolean).map((item) => (
                    <span key={item} className="iq-badge bg-[#E8F5F3] text-[#19635B] border border-[#C4E7E2]">{item}</span>
                  ))}
                </div>
              )}
            </div>
          </section>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="iq-card p-4">
              <div className="text-xs text-[#738196]">Total FYPs</div>
              <div className="mt-1 text-2xl font-bold text-[#193452]">{data.stats.total_projects}</div>
            </div>
            <div className="iq-card p-4">
              <div className="text-xs text-[#738196]">Approved</div>
              <div className="mt-1 text-2xl font-bold text-[#166534]">{data.stats.approved_projects}</div>
            </div>
            <div className="iq-card p-4">
              <div className="text-xs text-[#738196]">Reports Generated</div>
              <div className="mt-1 text-2xl font-bold text-[#376DB2]">{data.stats.reports_generated}</div>
            </div>
            <div className="iq-card p-4">
              <div className="text-xs text-[#738196]">Documents Analyzed</div>
              <div className="mt-1 text-2xl font-bold text-[#268B80]">{data.stats.documents_analyzed}</div>
            </div>
          </div>

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-base font-bold text-[#193452]">Portfolio Projects</h2>
            {!data.projects.length ? (
              <p className="text-xs text-[#738196]">No projects in your portfolio yet.</p>
            ) : (
              <div className="space-y-2.5">
                {data.projects.map((p) => (
                  <Link key={p.id} to={`/projects/${p.id}`} className="block rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 hover:border-[#376DB2] transition-colors">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="text-sm font-semibold text-[#193452]">{p.title}</div>
                        <div className="text-xs text-[#738196]">{p.domain} &middot; Novelty: {p.novelty_score ?? "—"}%</div>
                      </div>
                      <StatusPill status={p.review_status || p.status} />
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
