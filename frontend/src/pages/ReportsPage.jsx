import { useEffect, useState } from "react";
import { getStoredToken, projectsApi, reportsApi } from "../services/api";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [activeReport, setActiveReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    Promise.all([reportsApi.list(), projectsApi.list()])
      .then(([reportList, projectList]) => {
        setReports(reportList);
        setProjects(projectList);
        if (projectList.length > 0) {
          setSelectedProjectId(String(projectList[0].id));
        }
        if (reportList.length > 0) {
          setActiveReport(reportList[0]);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!selectedProjectId) return;
    setGenerating(true);
    setError("");
    try {
      const created = await reportsApi.generate(selectedProjectId);
      setReports((prev) => [created, ...prev]);
      setActiveReport(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (report) => {
    try {
      const token = getStoredToken();
      const res = await fetch(reportsApi.downloadUrl(report.id), {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        throw new Error("Failed to download report.");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `academia-iq-report-${report.id}.md`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError("");
    setSuccess("");
    try {
      await reportsApi.remove(deleteTarget.id);
      const remaining = reports.filter((r) => r.id !== deleteTarget.id);
      setReports(remaining);
      if (activeReport?.id === deleteTarget.id) {
        setActiveReport(remaining[0] || null);
      }
      setSuccess(`“${deleteTarget.title}” was deleted successfully.`);
      setDeleteTarget(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Automated Research Reports</h1>
        <p className="mt-1 text-sm text-slate-400">
          Generate structured Markdown evaluation reports combining novelty, duplication, paper
          analysis, and recorded feedback.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      <form
        onSubmit={handleGenerate}
        className="rounded-xl border border-slate-800 bg-slate-900 p-5 flex flex-wrap items-end gap-4"
      >
        <div className="flex-1 min-w-[220px]">
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Select Research Project
          </label>
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
          >
            {projects.length === 0 ? (
              <option value="">No projects available yet</option>
            ) : (
              projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))
            )}
          </select>
        </div>

        <button
          type="submit"
          disabled={generating || !selectedProjectId}
          className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-50 cursor-pointer"
        >
          {generating ? "Generating..." : "Generate Report"}
        </button>
      </form>

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading reports...
        </div>
      ) : reports.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
          No reports generated yet. Select a project above and click &ldquo;Generate Report&rdquo;.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div className="space-y-2.5">
            {reports.map((report) => (
              <div
                key={report.id}
                onClick={() => setActiveReport(report)}
                className={`rounded-xl border p-4 cursor-pointer transition-colors ${
                  activeReport?.id === report.id
                    ? "border-blue-500/50 bg-blue-500/10"
                    : "border-slate-800 bg-slate-900 hover:bg-slate-800/60"
                }`}
              >
                <div className="font-semibold text-sm text-white">{report.title}</div>
                <div className="mt-1 text-xs text-slate-400">
                  Created: {new Date(report.created_at).toLocaleString()}
                </div>
                <div className="mt-3 flex gap-2">
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDownload(report);
                    }}
                    className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-slate-700 cursor-pointer"
                  >
                    Download .md
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setDeleteTarget(report);
                    }}
                    className="rounded border border-rose-500/30 bg-rose-500/10 px-2.5 py-1 text-xs font-medium text-rose-300 hover:bg-rose-500/20 cursor-pointer"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900 p-5">
            {activeReport ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                  <h2 className="text-base font-semibold text-white">{activeReport.title}</h2>
                  <button
                    type="button"
                    onClick={() => handleDownload(activeReport)}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 cursor-pointer"
                  >
                    Export Markdown
                  </button>
                </div>
                <pre className="whitespace-pre-wrap font-mono text-xs sm:text-sm text-slate-200 leading-relaxed bg-slate-950/70 rounded-lg border border-slate-800 p-4 overflow-x-auto">
                  {activeReport.report_markdown}
                </pre>
              </div>
            ) : null}
          </div>
        </div>
      )}

      <DeleteConfirmationModal
        open={Boolean(deleteTarget)}
        itemType="Generated Report"
        itemName={deleteTarget?.title}
        impactText="The saved report content and download record will be permanently removed. The source project and related analysis remain unchanged."
        loading={deleting}
        onCancel={() => !deleting && setDeleteTarget(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
