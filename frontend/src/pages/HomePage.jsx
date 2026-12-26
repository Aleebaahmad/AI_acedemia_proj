import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { isFacultyUser } from "../components/ProtectedRoute";
import {
  IconArrowRight,
  IconCheckCircle,
  IconCopyCheck,
  IconMessage,
  IconShield,
  IconSparkle,
  IconUsers,
  LogoMark,
} from "../components/Icons";
import { healthApi } from "../services/api";

export default function HomePage() {
  const { user } = useAuth();
  const [health, setHealth] = useState(null);
  const faculty = user && isFacultyUser(user);
  const dashPath = faculty ? "/faculty/dashboard" : "/dashboard";

  useEffect(() => {
    let active = true;
    healthApi
      .check()
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#243247] flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 border-b border-[#E4EAF1] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 sm:px-6 h-16">
          <Link to="/" className="flex items-center gap-2.5">
            <LogoMark className="h-8 w-8" />
            <div>
              <span className="text-lg font-bold tracking-tight text-[#193452]">AcademiaIQ</span>
              <span className="hidden sm:inline-block ml-2 rounded-full bg-[#E8F5F3] px-2 py-0.5 text-[11px] font-semibold text-[#19635B]">
                Research Intelligence
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-2.5">
            {user ? (
              <Link to={dashPath} className="iq-btn-primary">
                Open {faculty ? "Faculty" : "Student"} Portal
                <IconArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login?portal=faculty" className="iq-btn-secondary hidden sm:inline-flex">
                  Faculty Portal
                </Link>
                <Link to="/login?portal=student" className="iq-btn-primary">
                  Student Portal
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="mx-auto max-w-6xl px-4 sm:px-6 pt-14 pb-12 lg:pt-20 lg:pb-16">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#D4E2F3] bg-[#EEF4FB] px-3 py-1 text-xs font-semibold text-[#193452]">
                <span className="h-2 w-2 rounded-full bg-[#268B80]" />
                Unified Academic FYP &amp; Research Platform
              </div>
              <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-[#193452] leading-[1.12]">
                Intelligent Research &amp; FYP Evaluation for Modern Universities
              </h1>
              <p className="text-base sm:text-lg text-[#5B6B82] leading-relaxed max-w-2xl">
                Empower students to discover original Final Year Project ideas and help faculty
                evaluate proposals, monitor departmental duplication, and gather anonymous Student
                Voice insights — all through one transparent platform.
              </p>

              {/* Entry Points */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 pt-2 max-w-xl">
                <Link
                  to={user ? "/dashboard" : "/login?portal=student"}
                  className="iq-card-hover p-4 flex items-start gap-3.5 border-[#D4E2F3]"
                >
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EEF4FB] text-[#376DB2]">
                    <IconSparkle className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="text-sm font-bold text-[#193452]">Student Portal</div>
                    <div className="mt-0.5 text-xs text-[#738196]">Discover. Develop. Improve.</div>
                  </div>
                </Link>
                <Link
                  to={user && faculty ? "/faculty/dashboard" : "/login?portal=faculty"}
                  className="iq-card-hover p-4 flex items-start gap-3.5 border-[#C4E7E2]"
                >
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#E8F5F3] text-[#268B80]">
                    <IconUsers className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="text-sm font-bold text-[#193452]">Faculty Portal</div>
                    <div className="mt-0.5 text-xs text-[#738196]">Evaluate. Monitor. Improve.</div>
                  </div>
                </Link>
              </div>
            </div>

            {/* Clean Academic Preview Card */}
            <div className="lg:col-span-5">
              <div className="iq-card p-6 space-y-5 shadow-md">
                <div className="flex items-center justify-between border-b border-[#E4EAF1] pb-4">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-[#738196]">
                      Core Intelligence Engines
                    </div>
                    <div className="mt-0.5 text-base font-bold text-[#193452]">
                      Live Shared Backend
                    </div>
                  </div>
                  <span className="iq-badge border border-[#C6EBD9] bg-[#ECFDF5] text-[#166534]">
                    {health ? "API Online" : "Connecting"}
                  </span>
                </div>

                <div className="space-y-3.5">
                  <div className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 flex items-start gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#EEF4FB] text-[#376DB2]">
                      <IconSparkle className="h-4.5 w-4.5" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold text-[#193452]">FYP Novelty Detection</h3>
                        <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 text-[10px] font-bold text-[#166534]">
                          ACTIVE
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#738196] leading-relaxed">
                        Structured proposal benchmarking with explainable methodology, objective,
                        feasibility, and differentiation evidence.
                      </p>
                    </div>
                  </div>

                  <div className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 flex items-start gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#E8F5F3] text-[#268B80]">
                      <IconCopyCheck className="h-4.5 w-4.5" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold text-[#193452]">
                          Research Duplication Detection
                        </h3>
                        <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 text-[10px] font-bold text-[#166534]">
                          ACTIVE
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-[#738196] leading-relaxed">
                        Idea and PDF/DOCX/TXT document comparison using TF-IDF similarity, lexical
                        overlap, section detection, and external scholarly metadata.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2.5 pt-2 border-t border-[#E4EAF1] text-center">
                  <div className="rounded-lg bg-[#F7F9FC] py-2.5 px-2">
                    <div className="text-xs font-bold text-[#193452]">RBAC</div>
                    <div className="text-[10px] text-[#738196]">Role-Enforced</div>
                  </div>
                  <div className="rounded-lg bg-[#F7F9FC] py-2.5 px-2">
                    <div className="text-xs font-bold text-[#193452]">Human-Loop</div>
                    <div className="text-[10px] text-[#738196]">Faculty Decisions</div>
                  </div>
                  <div className="rounded-lg bg-[#F7F9FC] py-2.5 px-2">
                    <div className="text-xs font-bold text-[#193452]">
                      {health?.database_backend ? health.database_backend.toUpperCase() : "SQL"}
                    </div>
                    <div className="text-[10px] text-[#738196]">Persisted DB</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Secondary Capabilities Grid */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6 pb-16">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div className="iq-card p-5 space-y-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#EEF4FB] text-[#376DB2]">
                <IconCheckCircle className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-[#193452]">Proposal Lifecycle &amp; Reviews</h2>
              <p className="text-xs leading-relaxed text-[#738196]">
                Full tracking from proposal submission and novelty check to faculty review, revision
                requests, supervision notes, approvals, and final repository archiving.
              </p>
            </div>
            <div className="iq-card p-5 space-y-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E8F5F3] text-[#268B80]">
                <IconMessage className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-[#193452]">Anonymous Student Voice</h2>
              <p className="text-xs leading-relaxed text-[#738196]">
                Supports English and Roman Urdu feedback with aspect-based sentiment analysis and
                privacy-threshold aggregation for department coordinators.
              </p>
            </div>
            <div className="iq-card p-5 space-y-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#F1F5FA] text-[#193452]">
                <IconShield className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-[#193452]">Verified Faculty Governance</h2>
              <p className="text-xs leading-relaxed text-[#738196]">
                Separate student registration and administrator-approved faculty access requests.
                Includes departmental invoice approvals and co-supervisor workflows.
              </p>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-[#E4EAF1] bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-5 text-xs text-[#738196]">
          <span>AcademiaIQ — Academic Research Intelligence Platform</span>
          <span>
            {health
              ? `Database: ${health.database_backend} · Corpus records: ${health.corpus_records ?? 0}`
              : "Connecting to FastAPI backend..."}
          </span>
        </div>
      </footer>
    </div>
  );
}
