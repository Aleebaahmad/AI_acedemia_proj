import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { approvalsApi, dashboardApi, invoicesApi, supervisorRequestsApi } from "../services/api";
import { ScoreBadge, getDuplicationTone, getNoveltyTone } from "../components/ScoreBadge";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function statusTone(status) {
  if (status === "Approved") return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  if (status === "Rejected") return "bg-rose-500/15 text-rose-300 border-rose-500/30";
  if (status === "Pending at Instructor") return "bg-blue-500/15 text-blue-300 border-blue-500/30";
  return "bg-amber-500/15 text-amber-300 border-amber-500/30";
}

function formatDate(value) {
  if (!value) return "—";
  const normalized =
    value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function ApproverDashboard({ user }) {
  const role = (user?.role || "").trim().toLowerCase();
  const isHod = role === "hod";
  const [counts, setCounts] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    approvalsApi
      .counts()
      .then((data) => {
        if (active) setCounts(data);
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
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            {isHod ? "HOD Dashboard" : "Supervisor Dashboard"}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Welcome back, {user?.full_name}
            {user?.institution ? ` · ${user.institution}` : ""}.
          </p>
        </div>
        <Link
          to="/approvals"
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
        >
          Open Approval Requests
        </Link>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading approval counts...
        </div>
      ) : counts ? (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-xl border border-amber-500/30 bg-slate-900 p-5">
            <div className="text-xs text-slate-400">Waiting for me</div>
            <div className="mt-1 text-3xl font-bold text-amber-300">{counts.waiting_for_me}</div>
          </div>
          <div className="rounded-xl border border-emerald-500/30 bg-slate-900 p-5">
            <div className="text-xs text-slate-400">Approved by me</div>
            <div className="mt-1 text-3xl font-bold text-emerald-300">{counts.approved_by_me}</div>
          </div>
          <div className="rounded-xl border border-rose-500/30 bg-slate-900 p-5">
            <div className="text-xs text-slate-400">Rejected by me</div>
            <div className="mt-1 text-3xl font-bold text-rose-300">{counts.rejected_by_me}</div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function StudentDashboard({ user }) {
  const [applications, setApplications] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([invoicesApi.list(), supervisorRequestsApi.list()])
      .then(([apps, reqs]) => {
        if (!active) return;
        setApplications(apps);
        setRequests(reqs);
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
  }, []);

  const counts = {
    "Pending at HOD": applications.filter((app) => app.status === "Pending at HOD").length,
    "Pending at Instructor": applications.filter(
      (app) => app.status === "Pending at Instructor"
    ).length,
    Approved: applications.filter((app) => app.status === "Approved").length,
    Rejected: applications.filter((app) => app.status === "Rejected").length,
  };
  const pendingRequests = requests.filter((req) => req.status.startsWith("Pending")).length;
  const approvedRequests = requests.filter((req) => req.status === "Approved").length;
  const rejectedRequests = requests.filter((req) => req.status === "Rejected").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Student Dashboard</h1>
          <p className="mt-1 text-sm text-slate-400">
            Welcome back, {user?.full_name}
            {user?.institution ? ` · ${user.institution}` : ""}.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/invoices"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
          >
            Student Invoice
          </Link>
          <Link
            to="/supervisor-requests"
            className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
          >
            Supervisor Requests
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading your dashboard...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-xl border border-amber-500/30 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Pending at HOD</div>
              <div className="mt-1 text-2xl font-bold text-amber-300">{counts["Pending at HOD"]}</div>
            </div>
            <div className="rounded-xl border border-blue-500/30 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Pending at Instructor</div>
              <div className="mt-1 text-2xl font-bold text-blue-300">
                {counts["Pending at Instructor"]}
              </div>
            </div>
            <div className="rounded-xl border border-emerald-500/30 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Approved</div>
              <div className="mt-1 text-2xl font-bold text-emerald-300">{counts.Approved}</div>
            </div>
            <div className="rounded-xl border border-rose-500/30 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Rejected</div>
              <div className="mt-1 text-2xl font-bold text-rose-300">{counts.Rejected}</div>
            </div>
          </div>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-white">Student Invoice Applications</h2>
              <Link
                to="/invoices"
                className="text-xs font-semibold text-blue-400 hover:text-blue-300"
              >
                Open Student Invoice &rarr;
              </Link>
            </div>
            {applications.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
                No Student Invoice applications yet. Open the Student Invoice page to submit one.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {applications.map((app) => (
                  <div
                    key={app.id}
                    className="rounded-lg border border-slate-800 bg-slate-950 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="font-medium text-slate-100 break-all">
                          {app.file_name}
                        </div>
                        <div className="text-xs text-slate-400">
                          Route: {app.route_label || "HOD then Instructor"}
                        </div>
                        {app.hod_name && (
                          <div className="text-xs text-slate-400">HOD: {app.hod_name}</div>
                        )}
                        {app.teacher_name && (
                          <div className="text-xs text-slate-400">
                            Instructor: {app.teacher_name}
                            {app.teacher_type
                              ? ` (${INSTRUCTOR_TYPE_LABELS[app.teacher_type] || app.teacher_type})`
                              : ""}
                          </div>
                        )}
                      </div>
                      <span
                        className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                          app.status
                        )}`}
                      >
                        {app.status}
                      </span>
                    </div>
                    {app.status === "Rejected" && app.rejection_note && (
                      <div className="mt-2 rounded-md border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                        Rejection note: {app.rejection_note}
                      </div>
                    )}
                    <div className="mt-2 text-xs text-slate-500">
                      Submitted: {formatDate(app.created_at)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-white">Supervisor Requests</h2>
              <Link
                to="/supervisor-requests"
                className="text-xs font-semibold text-blue-400 hover:text-blue-300"
              >
                Open Supervisor Requests &rarr;
              </Link>
            </div>
            <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">
                <div className="text-xs text-slate-400">Pending</div>
                <div className="mt-1 text-2xl font-bold text-amber-300">{pendingRequests}</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">
                <div className="text-xs text-slate-400">Approved</div>
                <div className="mt-1 text-2xl font-bold text-emerald-300">{approvedRequests}</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">
                <div className="text-xs text-slate-400">Rejected</div>
                <div className="mt-1 text-2xl font-bold text-rose-300">{rejectedRequests}</div>
              </div>
            </div>
            {requests.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
                No supervisor requests yet.
              </div>
            ) : (
              <div className="mt-4 divide-y divide-slate-800">
                {requests.slice(0, 3).map((req) => (
                  <div
                    key={req.id}
                    className="flex flex-wrap items-start justify-between gap-3 py-3"
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-slate-100">
                        {req.type_label} · {req.instructor_name || "—"}
                      </div>
                      <div className="text-xs text-slate-400">
                        Route: {req.route_label}
                      </div>
                    </div>
                    <span
                      className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                        req.status
                      )}`}
                    >
                      {req.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const role = (user?.role || "").trim().toLowerCase();
  const isApprover = role === "hod" || role === "instructor";
  const isStudent = role === "student" || role === "researcher" || role === "";

  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(!isApprover && !isStudent);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isApprover || isStudent) {
      setLoading(false);
      return;
    }
    let active = true;
    dashboardApi
      .summary()
      .then((data) => {
        if (active) setSummary(data);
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
  }, [isApprover, isStudent]);

  if (isApprover) {
    return <ApproverDashboard user={user} />;
  }

  if (isStudent) {
    return <StudentDashboard user={user} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Researcher Dashboard</h1>
          <p className="mt-1 text-sm text-slate-400">
            Welcome back, {user?.full_name}
            {user?.institution ? ` · ${user.institution}` : ""}.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/projects"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
          >
            + New Research Project
          </Link>
          <Link
            to="/analyze"
            className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
          >
            Quick Idea Check
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading dashboard metrics...
        </div>
      ) : summary ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Total Projects</div>
              <div className="mt-1 text-2xl font-bold text-white">{summary.total_projects}</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Analyzed Proposals</div>
              <div className="mt-1 text-2xl font-bold text-blue-400">
                {summary.analyzed_projects}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Papers Analyzed</div>
              <div className="mt-1 text-2xl font-bold text-emerald-400">{summary.total_papers}</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <div className="text-xs text-slate-400">Reports &amp; Corpus</div>
              <div className="mt-1 text-2xl font-bold text-slate-100">
                {summary.total_reports}{" "}
                <span className="text-xs font-normal text-slate-400">
                  / {summary.corpus_size} corpus
                </span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <ScoreBadge
              label="Avg Novelty Score"
              value={summary.average_novelty_score}
              tone={getNoveltyTone(summary.average_novelty_score)}
            />
            <ScoreBadge
              label="Avg Duplication Overlap"
              value={summary.average_duplication_score}
              tone={getDuplicationTone(summary.average_duplication_score)}
            />
            <ScoreBadge
              label="Avg Academic Clarity"
              value={summary.average_clarity_score}
              tone={getNoveltyTone(summary.average_clarity_score)}
            />
          </div>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">Recent Research Projects</h2>
              <Link to="/projects" className="text-xs font-semibold text-blue-400 hover:text-blue-300">
                View all &rarr;
              </Link>
            </div>

            {summary.recent_projects.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
                No projects submitted yet.{" "}
                <Link to="/projects" className="text-blue-400 font-semibold hover:underline">
                  Create your first research project
                </Link>
                .
              </div>
            ) : (
              <div className="mt-4 divide-y divide-slate-800">
                {summary.recent_projects.map((proj) => (
                  <Link
                    key={proj.id}
                    to={`/projects/${proj.id}`}
                    className="flex flex-wrap items-center justify-between gap-3 py-3.5 hover:bg-slate-800/40 px-2 rounded-lg transition-colors"
                  >
                    <div>
                      <div className="font-semibold text-slate-100">{proj.title}</div>
                      <div className="text-xs text-slate-400">
                        {proj.domain} &middot; Status: {proj.status}
                      </div>
                    </div>
                    <div className="flex items-center gap-3 text-xs">
                      <span className="rounded bg-slate-800 px-2.5 py-1 text-blue-300">
                        Novelty: {proj.novelty_score ?? "—"}%
                      </span>
                      <span className="rounded bg-slate-800 px-2.5 py-1 text-amber-300">
                        Overlap: {proj.duplication_score ?? "—"}%
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
