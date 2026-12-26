import { useEffect, useState } from "react";
import { DonutSummary, HorizontalBarChart } from "../components/Charts";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function FacultyAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .analytics()
      .then((res) => {
        setData(res);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="iq-card p-8 text-center text-sm text-[#738196]">Computing research analytics...</div>;

  const approvals = data?.approval_breakdown || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Research Analytics</h1>
        <p className="mt-1 text-sm text-[#738196]">{data?.evidence_note || "Live repository analytics computed from persisted records."}</p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {data && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-4">
              <h2 className="text-sm font-bold text-[#193452]">Proposal Approval Status</h2>
              <DonutSummary
                centerValue={String(data.total_projects)}
                centerLabel="Projects"
                segments={[
                  { label: "Approved", value: approvals.approved || 0, color: "#268B80" },
                  { label: "Pending", value: (approvals.pending || 0) + (approvals.in_review || 0), color: "#D97706" },
                  { label: "Revisions", value: approvals.revision_requested || 0, color: "#376DB2" },
                  { label: "Rejected", value: approvals.rejected || 0, color: "#B91C1C" },
                ]}
              />
            </section>

            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Research Domain Distribution</h2>
              <HorizontalBarChart
                items={(data.domain_distribution || []).map((d) => ({ label: d.domain, value: d.count }))}
                color="#376DB2"
                emptyText="No domain records available."
              />
            </section>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Year-wise Research Activity</h2>
              <HorizontalBarChart
                items={(data.year_activity || []).map((y) => ({ label: y.year, value: y.count }))}
                color="#268B80"
                emptyText="No year activity recorded."
              />
            </section>

            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Emerging &amp; Repeated Topics</h2>
              <div className="flex flex-wrap gap-2">
                {(data.emerging_topics || []).map((t) => (
                  <span key={t.topic} className="iq-badge bg-[#EEF4FB] text-[#193452] border border-[#D4E2F3]">
                    {t.topic} ({t.mentions})
                  </span>
                ))}
              </div>
              {data.underexplored_areas?.length > 0 && (
                <div className="pt-3 border-t border-[#E4EAF1] space-y-1.5">
                  <div className="text-xs font-semibold text-[#738196]">Potentially Underexplored Areas</div>
                  {data.underexplored_areas.map((a) => (
                    <div key={a.domain} className="text-xs text-[#243247]">
                      <strong>{a.domain}:</strong> <span className="text-[#738196]">{a.evidence}</span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
