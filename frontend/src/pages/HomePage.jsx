import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { healthApi } from "../services/api";

export default function HomePage() {
  const { user, supabaseConfig } = useAuth();
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");

  useEffect(() => {
    let active = true;
    healthApi
      .check()
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch((err) => {
        if (active) setHealthError(err.message);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen overflow-x-hidden bg-slate-950 text-white flex flex-col justify-between px-4 py-10">
      <header className="mx-auto w-full max-w-5xl flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="text-2xl font-bold text-blue-400">AcademiaIQ</span>
          <span className="rounded-full border border-slate-700 bg-slate-900 px-2.5 py-0.5 text-xs text-slate-300">
            Research Intelligence Platform
          </span>
        </div>
        <div className="flex items-center gap-3">
          {user ? (
            <Link
              to="/dashboard"
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
            >
              Open Dashboard
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
              >
                Create Account
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl py-12 space-y-10">
        <div className="max-w-3xl">
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-blue-400">
            AcademiaIQ
          </h1>
          <p className="mt-4 text-lg text-slate-300">
            AI-Powered FYP Novelty and Duplication Detection Platform
          </p>
          <p className="mt-3 text-sm sm:text-base text-slate-400 leading-relaxed">
            Evaluate research proposals, detect TF-IDF &amp; lexical overlap against your project
            corpus, parse academic PDFs, assess methodological readiness, and generate structured
            research evaluation reports.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              to={user ? "/projects" : "/register"}
              className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
            >
              {user ? "Manage Research Projects" : "Get Started as Researcher"}
            </Link>
            <Link
              to={user ? "/analyze" : "/login"}
              className="rounded-lg border border-slate-700 bg-slate-900 px-5 py-2.5 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
            >
              {user ? "Quick Idea Analyzer" : "Sign In to Workspace"}
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-200">FYP Novelty Detector</h2>
              <span className="shrink-0 whitespace-nowrap rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-400">
                Not active
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-400">
              Checks how new an FYP idea is against existing projects and research titles.
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-200">
                Research Duplication Detector
              </h2>
              <span className="shrink-0 whitespace-nowrap rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-400">
                Not active
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-400">
              Measures text overlap between a proposal and the existing project corpus.
            </p>
          </div>
          <Link
            to={user ? "/invoices" : "/login"}
            className="block rounded-xl border border-blue-500/40 bg-slate-900 p-5 hover:border-blue-400 transition-colors"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-white">Student Invoice</h2>
              <span className="shrink-0 whitespace-nowrap rounded bg-blue-600/20 px-2 py-0.5 text-[11px] text-blue-300">
                Active
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-400">
              Student application assistant. Upload an application and route it by email to the
              HOD and the teacher for approval.
            </p>
          </Link>
        </div>

        {/* Live System Connectivity Card */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Live Platform Integration Status
          </h3>
          {healthError ? (
            <p className="mt-2 text-sm text-rose-400">Backend offline: {healthError}</p>
          ) : health ? (
            <div className="mt-3 flex flex-wrap gap-3 text-xs">
              <span className="rounded-md border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-emerald-300">
                FastAPI: {health.status}
              </span>
              <span className="rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-300">
                Database: {health.database_backend}
              </span>
              <span className="rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-300">
                Supabase Auth:{" "}
                {supabaseConfig.enabled ? "Configured" : "Not configured (Local JWT active)"}
              </span>
              <span className="rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-300">
                Reference Corpus: {health.corpus_records} record(s)
              </span>
            </div>
          ) : (
            <p className="mt-2 text-sm text-slate-400">Checking backend connectivity...</p>
          )}
        </div>
      </main>

      <footer className="mx-auto w-full max-w-5xl border-t border-slate-800/80 pt-5 text-xs text-slate-500 flex flex-wrap justify-between gap-2">
        <span>AcademiaIQ — Academic Research Intelligence Platform</span>
        <span>FastAPI + React 19 + Tailwind CSS 4</span>
      </footer>
    </div>
  );
}
