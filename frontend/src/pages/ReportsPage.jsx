import { useEffect, useState } from "react";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { IconFileText } from "../components/Icons";
import { downloadWithAuth, projectsApi, reportsApi } from "../services/api";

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
      .then(([repList, projList]) => {
        setReports(repList);
        setProjects(projList);
        if (repList.length > 0) setActiveReport(repList[0]);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!selectedProjectId) return;
    setGenerating(true);
    setError("");
    setSuccess("");
    try {
      const created = await reportsApi.generate(selectedProjectId);
      setReports((prev) => [created, ...prev]);
      setActiveReport(created);
      setSelectedProjectId("");
      setSuccess("Structured evaluation report generated.");
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (report) => {
    try {
      const blob = await downloadWithAuth(`/api/v1/reports/${report.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `academia-iq-report-${report.id}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await reportsApi.remove(deleteTarget.id);
      setReports((prev) => prev.filter((r) => r.id !== deleteTarget.id));
      if (activeReport?.id === deleteTarget.id) setActiveReport(null);
      setSuccess("Report deleted.");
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
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">My Reports</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Generate, inspect, and download structured Markdown evaluation reports grounded in your real project analyses.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      <form onSubmit={handleGenerate} className="iq-card p-5 flex flex-wrap items-end gap-3">
        <div className="flex-1 min-w-[220px]">
          <label className="iq-label" htmlFor="rep-proj">Select FYP Proposal</label>
          <select
            id="rep-proj"
            required
            className="iq-input"
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
          >
            <option value="">Choose a proposal...</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.title}</option>
            ))}
          </select>
        </div>
        <button type="submit" disabled={generating || !selectedProjectId} className="iq-btn-primary">
          {generating ? "Generating..." : "Generate Report"}
        </button>
      </form>

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading reports...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <section className="iq-card lg:col-span-4 divide-y divide-[#E4EAF1] overflow-hidden">
            <div className="px-4 py-3 bg-[#F7F9FC] text-xs font-semibold uppercase tracking-wider text-[#738196]">
              Saved Reports ({reports.length})
            </div>
            {reports.length === 0 ? (
              <div className="p-6 text-center text-xs text-[#738196]">No reports generated yet.</div>
            ) : (
              reports.map((r) => (
                <div
                  key={r.id}
                  className={`p-4 cursor-pointer transition-colors ${
                    activeReport?.id === r.id ? "bg-[#EEF4FB]" : "hover:bg-[#F7F9FC]"
                  }`}
                  onClick={() => setActiveReport(r)}
                >
                  <div className="flex items-start gap-2.5">
                    <IconFileText className="h-4 w-4 text-[#376DB2] shrink-0 mt-0.5" />
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-semibold text-[#193452] truncate">{r.title}</div>
                      <div className="text-[11px] text-[#738196] mt-0.5">
                        {new Date(r.created_at).toLocaleString()}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </section>

          <section className="iq-card lg:col-span-8 p-5 sm:p-6 space-y-4">
            {!activeReport ? (
              <div className="py-12 text-center text-sm text-[#738196]">
                Select a report from the left panel to preview or download it.
              </div>
            ) : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E4EAF1] pb-4">
                  <div className="min-w-0">
                    <h2 className="text-base font-bold text-[#193452] truncate">{activeReport.title}</h2>
                    <p className="text-xs text-[#738196] mt-0.5">Generated {new Date(activeReport.created_at).toLocaleString()}</p>
                  </div>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => handleDownload(activeReport)} className="iq-btn-primary text-xs py-2 px-3.5">
                      Download .md
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(activeReport)}
                      className="rounded-[10px] border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs font-semibold text-[#B91C1C] hover:bg-red-100 cursor-pointer"
                    >
                      Delete
                    </button>
                  </div>
                </div>
                <pre className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 text-xs leading-relaxed text-[#243247] whitespace-pre-wrap overflow-x-auto font-sans">
                  {activeReport.report_markdown}
                </pre>
              </>
            )}
          </section>
        </div>
      )}

      <DeleteConfirmationModal
        open={Boolean(deleteTarget)}
        itemName={deleteTarget?.title}
        itemType="Report"
        impactText="This removes the generated report permanently."
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
