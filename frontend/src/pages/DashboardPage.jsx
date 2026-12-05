import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { dashboardApi } from "../services/api";
import { ScoreBadge, getDuplicationTone, getNoveltyTone } from "../components/ScoreBadge";

export default function DashboardPage() {
  const { user, supabaseConfig, authConfig } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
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
  }, []);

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

      {!supabaseConfig.enabled && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs sm:text-sm text-amber-200">
          <strong>Configuration Note:</strong> Supabase environment variables are not configured in{" "}
          <code>.env</code>. Running on <strong>{authConfig?.database_backend || "sqlite"}</strong>{" "}
          with Local JWT Auth. Add <code>SUPABASE_URL</code>, <code>SUPABASE_ANON_KEY</code>,{" "}
          <code>SUPABASE_JWT_SECRET</code>, and <code>DATABASE_URL</code> when ready to connect
          cloud Supabase.
        </div>
      )}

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
