import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { projectsApi, reportsApi } from "../services/api";

export default function ProjectDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionMsg, setActionMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({
    title: "",
    domain: "",
    abstract: "",
    problem_statement: "",
    methodology: "",
    keywords: "",
    status: "analyzed",
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    projectsApi
      .get(id)
      .then((data) => {
        if (!active) return;
        setProject(data);
        setEditForm({
          title: data.title,
          domain: data.domain,
          abstract: data.abstract,
          problem_statement: data.problem_statement,
          methodology: data.methodology || "",
          keywords: data.keywords || "",
          status: data.status,
        });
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
  }, [id]);

  const handleReanalyze = async () => {
    setBusy(true);
    setError("");
    setActionMsg("");
    try {
      const updated = await projectsApi.analyze(id);
      setProject(updated);
      setActionMsg("Re-analysis completed against the current corpus.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setActionMsg("");
    try {
      const updated = await projectsApi.update(id, editForm);
      setProject(updated);
      setEditing(false);
      setActionMsg("Project updated. Click 'Re-run AI Analysis' to refresh scores.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateReport = async () => {
    setBusy(true);
    setError("");
    try {
      await reportsApi.generate(id);
      navigate("/reports");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
        Loading project details...
      </div>
    );
  }

  if (!project) {
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error || "Project not found."}
        </div>
        <Link to="/projects" className="text-sm font-semibold text-blue-400 hover:underline">
          &larr; Back to Projects
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/projects" className="text-xs font-semibold text-blue-400 hover:text-blue-300">
            &larr; All Projects
          </Link>
          <h1 className="mt-2 text-2xl font-bold text-white">{project.title}</h1>
          <div className="mt-1 text-xs text-slate-400">
            Domain: <span className="text-slate-200">{project.domain}</span> &middot; Status:{" "}
            <span className="text-slate-200">{project.status}</span>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => setEditing((prev) => !prev)}
            className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 cursor-pointer"
          >
            {editing ? "Cancel Edit" : "Edit Proposal"}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={handleReanalyze}
            className="rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-60 cursor-pointer"
          >
            {busy ? "Working..." : "Re-run AI Analysis"}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={handleGenerateReport}
            className="rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-60 cursor-pointer"
          >
            Generate Report
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}
      {actionMsg && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-300">
          {actionMsg}
        </div>
      )}

      {editing ? (
        <form
          onSubmit={handleSaveEdit}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Title</label>
              <input
                type="text"
                required
                value={editForm.title}
                onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Domain</label>
              <input
                type="text"
                required
                value={editForm.domain}
                onChange={(e) => setEditForm({ ...editForm, domain: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Abstract</label>
            <textarea
              rows={3}
              required
              value={editForm.abstract}
              onChange={(e) => setEditForm({ ...editForm, abstract: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Problem Statement
            </label>
            <textarea
              rows={2}
              required
              value={editForm.problem_statement}
              onChange={(e) => setEditForm({ ...editForm, problem_statement: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Methodology</label>
              <textarea
                rows={2}
                value={editForm.methodology}
                onChange={(e) => setEditForm({ ...editForm, methodology: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Keywords</label>
              <input
                type="text"
                value={editForm.keywords}
                onChange={(e) => setEditForm({ ...editForm, keywords: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={busy}
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 cursor-pointer"
            >
              Save Changes
            </button>
          </div>
        </form>
      ) : (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4">
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Abstract
            </h2>
            <p className="mt-1 text-sm text-slate-200 leading-relaxed">{project.abstract}</p>
          </div>
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Problem Statement
            </h2>
            <p className="mt-1 text-sm text-slate-200 leading-relaxed">
              {project.problem_statement}
            </p>
          </div>
          {project.methodology && (
            <div>
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Methodology
              </h2>
              <p className="mt-1 text-sm text-slate-200 leading-relaxed">{project.methodology}</p>
            </div>
          )}
          {project.keywords && (
            <div>
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Keywords
              </h2>
              <p className="mt-1 text-sm text-slate-300">{project.keywords}</p>
            </div>
          )}
        </div>
      )}

      <AnalysisResultsPanel analysis={project.analysis_summary} />
    </div>
  );
}
