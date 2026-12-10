import { useEffect, useState } from "react";
import { papersApi, projectsApi } from "../services/api";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";

export default function PapersPage() {
  const [papers, setPapers] = useState([]);
  const [projects, setProjects] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [projectId, setProjectId] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    Promise.all([papersApi.list(), projectsApi.list()])
      .then(([paperList, projectList]) => {
        setPapers(paperList);
        setProjects(projectList);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select a .pdf, .txt, or .md file first.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      const created = await papersApi.upload(selectedFile, projectId || null);
      setPapers((prev) => [created, ...prev]);
      setSelectedFile(null);
      e.target.reset();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError("");
    setSuccess("");
    try {
      await papersApi.remove(deleteTarget.id);
      setPapers((prev) => prev.filter((p) => p.id !== deleteTarget.id));
      setSuccess(`“${deleteTarget.filename}” was deleted successfully.`);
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
        <h1 className="text-2xl font-bold text-white">Research Paper Analysis</h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload a PDF, TXT, or Markdown paper (up to 10 MB) to detect academic sections,
          extract TF-IDF keyphrases, and measure overlap against your stored corpus.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      <form
        onSubmit={handleUpload}
        className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Select Paper (.pdf, .txt, .md) *
            </label>
            <input
              type="file"
              accept=".pdf,.txt,.md"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-slate-800 file:px-3.5 file:py-2 file:text-xs file:font-semibold file:text-slate-200 hover:file:bg-slate-700"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Link to Project (Optional)
            </label>
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            >
              <option value="">Standalone Paper Analysis</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={uploading}
            className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 cursor-pointer"
          >
            {uploading ? "Analyzing Document..." : "Upload & Analyze Paper"}
          </button>
        </div>
      </form>

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading paper analyses...
        </div>
      ) : papers.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
          No papers uploaded yet.
        </div>
      ) : (
        <div className="space-y-4">
          {papers.map((paper) => (
            <div
              key={paper.id}
              className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-white">{paper.filename}</h2>
                  <div className="mt-1 text-xs text-slate-400">
                    {paper.file_type.toUpperCase()} &middot; {paper.word_count} words &middot;{" "}
                    {paper.page_count} page(s) &middot; Clarity:{" "}
                    {paper.summary_notes?.clarity_score ?? "—"}% (
                    {paper.summary_notes?.tone_label || "N/A"})
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-amber-500/15 px-2.5 py-1 text-xs font-semibold text-amber-300">
                    Overlap: {paper.duplication_score}%
                  </span>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(paper)}
                    className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 cursor-pointer"
                  >
                    Delete
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="font-semibold text-slate-300 mb-1.5">Detected Sections</div>
                  <div className="flex flex-wrap gap-1.5">
                    {paper.detected_sections.length > 0 ? (
                      paper.detected_sections.map((sec) => (
                        <span
                          key={sec}
                          className="rounded bg-emerald-500/15 px-2 py-0.5 text-emerald-300"
                        >
                          {sec}
                        </span>
                      ))
                    ) : (
                      <span className="text-slate-500">No standard headings detected</span>
                    )}
                  </div>
                </div>

                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="font-semibold text-slate-300 mb-1.5">Top Extracted Keyphrases</div>
                  <div className="flex flex-wrap gap-1.5">
                    {paper.top_keywords.length > 0 ? (
                      paper.top_keywords.map((kw) => (
                        <span key={kw} className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">
                          {kw}
                        </span>
                      ))
                    ) : (
                      <span className="text-slate-500">No keyphrases extracted</span>
                    )}
                  </div>
                </div>
              </div>

              {paper.summary_notes?.duplication_note && (
                <p className="text-xs text-slate-400">{paper.summary_notes.duplication_note}</p>
              )}
            </div>
          ))}
        </div>
      )}

      <DeleteConfirmationModal
        open={Boolean(deleteTarget)}
        itemType="Paper Analysis"
        itemName={deleteTarget?.filename}
        impactText="The extracted sections, keywords, overlap results, and saved analysis record will be removed."
        loading={deleting}
        onCancel={() => !deleting && setDeleteTarget(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
