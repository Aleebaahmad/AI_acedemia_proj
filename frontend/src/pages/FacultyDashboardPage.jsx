import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { HorizontalBarChart, MetricBar } from "../components/Charts";
import { IconAlert, IconClipboard, IconUserCheck } from "../components/Icons";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function FacultyDashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .dashboard()
      .then((res) => {
        setData(res);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
            Faculty Overview
          </h1>
          <p className="mt-1 text-sm text-[#738196]">
            Welcome back, {user?.full_name} &middot; Scope:{" "}
            <strong className="text-[#243247] capitalize">{data?.scope || "loading"}</strong>
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/faculty/requests" className="iq-btn-secondary">
            <IconUserCheck className="h-4 w-4 text-[#268B80]" />
            Requests ({data?.pending_supervision_requests ?? 0})
          </Link>
          <Link to="/faculty/reviews" className="iq-btn-primary">
            <IconClipboard className="h-4 w-4" />
            Review Proposals
          </Link>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {/* KPI Strip — 100% live DB metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {[
          { label: "Supervised Students", value: data?.assigned_students ?? "—", tone: "text-[#193452]", sub: `${data?.active_projects ?? 0} active projects` },
          { label: "Pending Requests", value: data?.pending_supervision_requests ?? "—", tone: "text-[#92400E]", sub: "Incoming supervision" },
          { label: "Accepted Requests", value: data?.accepted_supervision_requests ?? "—", tone: "text-[#166534]", sub: "Confirmed students" },
          { label: "Awaiting Review", value: data?.awaiting_review ?? "—", tone: "text-[#376DB2]", sub: "Proposals pending" },
          { label: "Approved Proposals", value: data?.approved_proposals ?? "—", tone: "text-[#268B80]", sub: `${data?.revision_requests ?? 0} need revision` },
          { label: "Avg Progress", value: data ? `${data.average_progress}%` : "—", tone: "text-[#193452]", sub: `${data?.unread_notifications ?? 0} unread alerts` },
        ].map((kpi) => (
          <div key={kpi.label} className="iq-card p-4">
            <div className="text-[11px] font-medium text-[#738196]">{kpi.label}</div>
            <div className={`mt-1.5 text-2xl font-bold tracking-tight ${kpi.tone}`}>
              {loading ? "…" : kpi.value}
            </div>
            <div className="mt-1 text-[11px] text-[#738196]">{kpi.sub}</div>
          </div>
        ))}
      </div>

      {/* Main Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <section className="iq-card p-5 lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-[#193452]">Recently Updated Projects</h2>
            <Link to="/faculty/reviews" className="text-xs font-semibold text-[#376DB2] hover:underline">Open review queue</Link>
          </div>
          {loading ? (
            <div className="py-8 text-center text-sm text-[#738196]">Loading submissions...</div>
          ) : !data?.recent_submissions?.length ? (
            <div className="rounded-xl border border-dashed border-[#D4E2F3] bg-[#F7F9FC] p-8 text-center space-y-2 text-xs text-[#738196]">
              <div className="font-semibold text-[#193452]">No assigned student projects yet</div>
              <p>Accept incoming student supervision requests to begin tracking projects here.</p>
              <Link to="/faculty/requests" className="iq-btn-secondary mt-2 inline-flex text-xs py-1.5 px-3">
                View Supervision Requests
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {data.recent_submissions.map((p) => (
                <Link
                  key={p.id}
                  to={`/projects/${p.id}`}
                  className="block rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-2 hover:border-[#376DB2] transition-colors"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-[#193452]">{p.title}</div>
                      <div className="text-xs text-[#738196]">
                        {p.owner_name || "Student"} &middot; {p.domain} &middot; Novelty: {p.novelty_score ?? "—"}%
                      </div>
                    </div>
                    <StatusPill status={p.review_status || p.status} />
                  </div>
                  <MetricBar label="Progress" value={p.progress_percent ?? 0} color="#268B80" />
                </Link>
              ))}
            </div>
          )}
        </section>

        <div className="lg:col-span-5 space-y-5">
          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Research Domain Trends</h2>
            <HorizontalBarChart
              items={(data?.research_trends || []).map((t) => ({ label: t.domain, value: t.count }))}
              color="#376DB2"
              emptyText="No trend data yet."
            />
          </section>

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Upcoming Deadlines</h2>
            {!data?.upcoming_deadlines?.length ? (
              <p className="text-xs text-[#738196]">No upcoming deadlines recorded.</p>
            ) : (
              <ul className="space-y-2 text-xs">
                {data.upcoming_deadlines.map((d) => (
                  <li key={d.project_id} className="flex items-center justify-between gap-2">
                    <Link to={`/projects/${d.project_id}`} className="truncate font-medium text-[#193452] hover:text-[#376DB2]">
                      {d.title}
                    </Link>
                    <span className="iq-badge bg-[#FFFBEB] text-[#92400E] border border-[#FDE68A] shrink-0">{d.deadline}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {data?.alerts?.length > 0 && (
            <section className="iq-card p-5 space-y-2.5">
              <div className="flex items-center gap-2 text-sm font-bold text-[#991B1B]">
                <IconAlert className="h-4 w-4" />
                Department Alerts
              </div>
              {data.alerts.map((a) => (
                <div key={a.id} className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">
                  <div className="font-semibold">{a.aspect} ({a.severity})</div>
                  <div>{a.trend}</div>
                </div>
              ))}
            </section>
          )}
        </div>
      </div>

      {/* Recent Activity */}
      {data?.recent_activities?.length > 0 && (
        <section className="iq-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-[#193452]">Recent Activity &amp; Notifications</h2>
            <Link to="/notifications" className="text-xs font-semibold text-[#376DB2] hover:underline">View all</Link>
          </div>
          <div className="divide-y divide-[#E4EAF1]">
            {data.recent_activities.map((act) => (
              <div key={act.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <span className="font-semibold text-[#193452]">{act.title}</span>
                  <span className="text-[#738196]"> — {act.message}</span>
                </div>
                <span className="text-[#9AA6B8] shrink-0">
                  {act.created_at ? new Date(act.created_at).toLocaleDateString() : ""}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
