import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MetricBar } from "../components/Charts";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function FacultyStudentsPage({ progressMode = false }) {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .students()
      .then((rows) => {
        setStudents(rows);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
          {progressMode ? "Project Progress" : "My Students"}
        </h1>
        <p className="mt-1 text-sm text-[#738196]">
          {progressMode
            ? "Monitor milestones, completion percentages, and deadlines across your authorized students."
            : "View students within your authorized supervision or departmental scope."}
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading student roster...</div>
      ) : students.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">
          No students are currently assigned within your access scope.
        </div>
      ) : (
        <div className="space-y-4">
          {students.map((s) => (
            <section key={s.id} className="iq-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-[#193452]">{s.full_name}</h2>
                  <div className="text-xs text-[#738196]">
                    {s.email} &middot; {s.department || s.institution || "University"} &middot; {s.project_count} project(s)
                  </div>
                </div>
                <div className="w-44">
                  <MetricBar label="Avg Progress" value={s.average_progress} color="#268B80" />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {s.projects.map((p) => (
                  <div key={p.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 space-y-2 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <Link to={`/projects/${p.id}`} className="font-semibold text-[#193452] hover:text-[#376DB2]">
                        {p.title}
                      </Link>
                      <StatusPill status={p.review_status || p.status} />
                    </div>
                    <div className="text-[#738196]">{p.domain}{p.deadline ? ` · Due ${p.deadline}` : ""}</div>
                    <MetricBar label="Completion" value={p.progress_percent ?? 0} color="#376DB2" />
                    <div className="flex flex-wrap gap-3 pt-1 text-[11px] font-semibold">
                      <Link to={`/projects/${p.id}`} className="text-[#376DB2] hover:underline">Open Project</Link>
                      <Link to="/faculty/supervision" className="text-[#268B80] hover:underline">Track Progress</Link>
                      <Link to="/faculty/reviews" className="text-[#193452] hover:underline">Review</Link>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
