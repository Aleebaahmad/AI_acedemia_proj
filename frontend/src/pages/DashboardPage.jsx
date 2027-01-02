import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { isFacultyUser } from "../components/ProtectedRoute";
import {
  IconArrowRight,
  IconCopyCheck,
  IconFileText,
  IconFolder,
  IconReceipt,
  IconSparkle,
  IconUserCheck,
} from "../components/Icons";
import { MetricBar } from "../components/Charts";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { dashboardApi, invoicesApi } from "../services/api";

function formatShortDate(value) {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString();
}

export default function DashboardPage() {
  const { user } = useAuth();
  const faculty = isFacultyUser(user);
  const [summary, setSummary] = useState(null);
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (faculty) return;
    let active = true;
    Promise.all([dashboardApi.summary(), invoicesApi.list().catch(() => [])])
      .then(([data, apps]) => {
        if (!active) return;
        setSummary(data);
        setApplications(apps || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [faculty]);

  const invoiceCounts = {
    "Pending at HOD": applications.filter((app) => app.status === "Pending at HOD").length,
    "Pending at Instructor": applications.filter((app) => app.status === "Pending at Instructor").length,
    Approved: applications.filter((app) => app.status === "Approved").length,
    Rejected: applications.filter((app) => app.status === "Rejected").length,
  };

  if (faculty) {
    return <Navigate to="/faculty/dashboard" replace />;
  }

  return (
    <div className="space-y-6">
      {/* Greeting Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
            Welcome back, {user?.full_name}
          </h1>
          <p className="mt-1 text-sm text-[#738196]">
            {user?.institution || "Student Research Workspace"} &middot; Track your FYPs, novelty assessments, and deadlines.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/duplication-detector" className="iq-btn-secondary">
            <IconCopyCheck className="h-4 w-4 text-[#268B80]" />
            Duplication Detector
          </Link>
          <Link to="/novelty-checker" className="iq-btn-primary">
            <IconSparkle className="h-4 w-4" />
            Check FYP Novelty
          </Link>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Submitted FYPs", value: summary?.total_projects ?? "—", tone: "text-[#193452]", sub: `${summary?.analyzed_projects ?? 0} analyzed` },
          { label: "Pending Reviews", value: summary?.pending_reviews ?? "—", tone: "text-[#92400E]", sub: "Awaiting faculty decision" },
          { label: "Approved Projects", value: summary?.approved_projects ?? "—", tone: "text-[#166534]", sub: `${summary?.completed_projects ?? 0} completed` },
          { label: "Pending Revisions", value: summary?.revision_requests ?? "—", tone: "text-[#376DB2]", sub: `${summary?.total_reports ?? 0} reports saved` },
        ].map((kpi) => (
          <div key={kpi.label} className="iq-card p-5">
            <div className="text-xs font-medium text-[#738196]">{kpi.label}</div>
            <div className={`mt-1.5 text-3xl font-bold tracking-tight ${kpi.tone}`}>
              {loading ? "…" : kpi.value}
            </div>
            <div className="mt-1 text-[11px] text-[#738196]">{kpi.sub}</div>
          </div>
        ))}
      </div>

      {/* Primary AI Module Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Link
          to="/novelty-checker"
          className="iq-card-hover p-5 flex items-start justify-between gap-4 border-[#D4E2F3]"
        >
          <div className="space-y-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#EEF4FB] text-[#376DB2]">
              <IconSparkle className="h-5 w-5" />
            </div>
            <h2 className="text-base font-bold text-[#193452]">FYP Novelty Checker</h2>
            <p className="text-xs leading-relaxed text-[#738196]">
              Submit your title, abstract, problem statement, objectives, and methodology to receive
              an explainable novelty breakdown against accessible records.
            </p>
            <div className="inline-flex items-center gap-1 text-xs font-semibold text-[#376DB2] pt-1">
              Open checker <IconArrowRight className="h-3.5 w-3.5" />
            </div>
          </div>
        </Link>

        <Link
          to="/duplication-detector"
          className="iq-card-hover p-5 flex items-start justify-between gap-4 border-[#C4E7E2]"
        >
          <div className="space-y-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F5F3] text-[#268B80]">
              <IconCopyCheck className="h-5 w-5" />
            </div>
            <h2 className="text-base font-bold text-[#193452]">Research Duplication Detector</h2>
            <p className="text-xs leading-relaxed text-[#738196]">
              Assess a research idea against departmental and scholarly records, or upload PDF, DOCX,
              and TXT documents for section and similarity evidence.
            </p>
            <div className="inline-flex items-center gap-1 text-xs font-semibold text-[#268B80] pt-1">
              Open detector <IconArrowRight className="h-3.5 w-3.5" />
            </div>
          </div>
        </Link>
      </div>

      {/* Main Content Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Recent FYPs & Latest Novelty Assessments */}
        <section className="iq-card p-5 lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-[#193452]">Latest Novelty Assessments</h2>
              <p className="text-xs text-[#738196]">Persisted directly from your FYP proposals.</p>
            </div>
            <Link to="/projects" className="text-xs font-semibold text-[#376DB2] hover:underline">
              View all
            </Link>
          </div>

          {loading ? (
            <div className="py-8 text-center text-sm text-[#738196]">Loading projects...</div>
          ) : !summary?.recent_projects?.length ? (
            <div className="rounded-xl border border-dashed border-[#D4E2F3] bg-[#F7F9FC] p-8 text-center space-y-3">
              <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-white border border-[#E4EAF1] text-[#738196]">
                <IconFolder className="h-5 w-5" />
              </div>
              <div>
                <div className="text-sm font-semibold text-[#193452]">No FYPs submitted yet</div>
                <p className="mt-1 text-xs text-[#738196]">
                  Run your first proposal through the FYP Novelty Checker to see real metrics here.
                </p>
              </div>
              <Link to="/novelty-checker" className="iq-btn-primary">
                Start Proposal Check
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {summary.recent_projects.map((proj) => (
                <Link
                  key={proj.id}
                  to={`/projects/${proj.id}`}
                  className="block rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 hover:border-[#376DB2] transition-colors"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-[#193452]">{proj.title}</div>
                      <div className="mt-0.5 text-xs text-[#738196]">
                        {proj.domain} &middot; Updated {formatShortDate(proj.updated_at)}
                      </div>
                    </div>
                    <StatusPill status={proj.review_status || proj.status} />
                  </div>
                  <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <MetricBar label="Novelty" value={proj.novelty_score ?? 0} color="#268B80" />
                    <MetricBar label="Similarity" value={proj.duplication_score ?? 0} color="#376DB2" />
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Right Column: Deadlines, Reports, Activity, Admin Requests */}
        <div className="lg:col-span-5 space-y-5">
          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Average Research Metrics</h2>
            <div className="space-y-3">
              <MetricBar label="Avg Novelty Score" value={summary?.average_novelty_score ?? 0} color="#268B80" />
              <MetricBar label="Avg Similarity Overlap" value={summary?.average_duplication_score ?? 0} color="#D97706" />
              <MetricBar label="Avg Academic Clarity" value={summary?.average_clarity_score ?? 0} color="#376DB2" />
            </div>
            <div className="pt-2 border-t border-[#E4EAF1] flex items-center justify-between text-xs text-[#738196]">
              <span>Reference corpus records</span>
              <span className="font-semibold text-[#193452]">{summary?.corpus_size ?? 0}</span>
            </div>
          </section>

          <section className="iq-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#193452]">Recent Reports</h2>
              <Link to="/reports" className="text-xs font-semibold text-[#376DB2] hover:underline">
                Open reports
              </Link>
            </div>
            {!summary?.recent_reports?.length ? (
              <p className="text-xs text-[#738196]">No generated reports yet.</p>
            ) : (
              <ul className="space-y-2">
                {summary.recent_reports.map((rep) => (
                  <li key={rep.id} className="flex items-center gap-2.5 text-xs">
                    <IconFileText className="h-4 w-4 text-[#376DB2] shrink-0" />
                    <span className="truncate font-medium text-[#243247] flex-1">{rep.title}</span>
                    <span className="text-[#738196] shrink-0">{formatShortDate(rep.created_at)}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Upcoming Deadlines</h2>
            {!summary?.upcoming_deadlines?.length ? (
              <p className="text-xs text-[#738196]">No deadlines set on your FYPs yet.</p>
            ) : (
              <ul className="space-y-2">
                {summary.upcoming_deadlines.map((item) => (
                  <li key={item.project_id} className="flex items-center justify-between gap-2 text-xs">
                    <Link to={`/projects/${item.project_id}`} className="truncate font-medium text-[#193452] hover:text-[#376DB2]">
                      {item.title}
                    </Link>
                    <span className="iq-badge bg-[#FFFBEB] text-[#92400E] border border-[#FDE68A] shrink-0">
                      {item.deadline}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Compact link to friend-contributed invoice & supervisor request flows */}
          <div className="grid grid-cols-2 gap-3">
            <Link to="/fyp-supervisor-request" className="iq-card-hover p-3.5 text-xs space-y-1">
              <IconUserCheck className="h-4 w-4 text-[#268B80]" />
              <div className="font-semibold text-[#193452]">FYP Supervisor Request</div>
              <div className="text-[#738196]">{summary?.pending_supervisor_requests ?? 0} pending</div>
            </Link>
            <Link to="/invoices" className="iq-card-hover p-3.5 text-xs space-y-1">
              <IconReceipt className="h-4 w-4 text-[#376DB2]" />
              <div className="font-semibold text-[#193452]">Student Invoices</div>
              <div className="text-[#738196]">{summary?.pending_invoices ?? 0} pending</div>
            </Link>
          </div>
        </div>
      </div>

      {/* Student Invoice status and recent applications */}
      <section className="iq-card p-5 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-[#193452]">Student Invoice Applications</h2>
            <p className="text-xs text-[#738196]">Track the email approval status of your invoice requests.</p>
          </div>
          <Link to="/invoices" className="text-xs font-semibold text-[#376DB2] hover:underline">
            Open Student Invoice
          </Link>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: "Pending at HOD", value: invoiceCounts["Pending at HOD"], tone: "text-[#92400E]" },
            { label: "Pending at Instructor", value: invoiceCounts["Pending at Instructor"], tone: "text-[#2C5A96]" },
            { label: "Approved", value: invoiceCounts.Approved, tone: "text-[#166534]" },
            { label: "Rejected", value: invoiceCounts.Rejected, tone: "text-[#991B1B]" },
          ].map((item) => (
            <div key={item.label} className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
              <div className="text-xs text-[#738196]">{item.label}</div>
              <div className={`mt-1 text-2xl font-bold ${item.tone}`}>
                {loading ? "\u2026" : item.value}
              </div>
            </div>
          ))}
        </div>
        {loading ? (
          <p className="text-sm text-[#738196]">Loading applications...</p>
        ) : applications.length === 0 ? (
          <div className="rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
            No Student Invoice applications yet. Open the Student Invoice page to submit one.
          </div>
        ) : (
          <div className="space-y-3">
            {applications.slice(0, 5).map((app) => (
              <div key={app.id} className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium text-[#193452] break-all">{app.file_name}</span>
                      {app.is_urgent && (
                        <span className="inline-block shrink-0 rounded bg-[#B91C1C] px-2 py-0.5 text-[10px] font-bold tracking-wide text-white">
                          URGENT
                        </span>
                      )}
                    </div>
                    {app.is_urgent && app.urgency_reason && (
                      <div className="text-xs text-[#991B1B]">
                        Urgency reason: {app.urgency_reason}
                      </div>
                    )}
                    <div className="text-xs text-[#738196]">
                      Route: {app.route_label || "HOD then Instructor"}
                    </div>
                    {app.hod_name && (
                      <div className="text-xs text-[#738196]">HOD: {app.hod_name}</div>
                    )}
                    {app.teacher_name && (
                      <div className="text-xs text-[#738196]">Instructor: {app.teacher_name}</div>
                    )}
                  </div>
                  <StatusPill status={app.status} />
                </div>
                {app.status === "Rejected" && app.rejection_note && (
                  <div className="mt-2 text-xs text-[#991B1B]">Rejection note: {app.rejection_note}</div>
                )}
                <div className="mt-2 text-xs text-[#738196]">
                  Submitted: {formatShortDate(app.created_at)}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Recent Activities */}
      {summary?.recent_activities?.length > 0 && (
        <section className="iq-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#193452]">Recent Activity</h2>
          <div className="divide-y divide-[#E4EAF1]">
            {summary.recent_activities.map((act) => (
              <div key={act.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <span className="font-semibold text-[#193452]">{act.title}</span>
                  <span className="text-[#738196]"> — {act.message}</span>
                </div>
                <span className="text-[#9AA6B8] shrink-0">{formatShortDate(act.created_at)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
