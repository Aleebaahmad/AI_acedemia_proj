import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { projectsApi } from "../services/api";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";

const INITIAL_FORM = {
  title: "",
  domain: "",
  abstract: "",
  problem_statement: "",
  methodology: "",
  keywords: "",
};

export default function ProjectsPage() {
  const { user } = useAuth();
  const role = (user?.role || "student").trim().toLowerCase();
  const isStudent = role === "student" || role === "researcher";
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [success, setSuccess] = useState("");

  const loadProjects = async () => {
    setLoading(true);
    try {
      const data = await projectsApi.list();
      setProjects(data);
      setError("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const created = await projectsApi.create(form);
      setProjects((prev) => [created, ...prev]);
      setForm(INITIAL_FORM);
      setShowForm(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError("");
    setSuccess("");
    try {
      await projectsApi.remove(deleteTarget.id);
      setProjects((prev) => prev.filter((p) => p.id !== deleteTarget.id));
      setSuccess(`“${deleteTarget.title}” was deleted successfully.`);
      setDeleteTarget(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  const filtered = projects.filter(
    (p) =>
      p.title.toLowerCase().includes(search.toLowerCase()) ||
      p.domain.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Research Projects</h1>
          <p className="mt-1 text-sm text-slate-400">
            Submit proposals to automatically evaluate duplication, novelty, and academic clarity.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          {isStudent && (
            <Link
              to="/supervisor-requests"
              className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
            >
              Research supervisor request
            </Link>
          )}
          <button
            type="button"
            onClick={() => setShowForm((prev) => !prev)}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors cursor-pointer"
          >
            {showForm ? "Cancel" : "+ Submit New Project"}
          </button>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 sm:p-6 space-y-4"
        >
          <h2 className="text-lg font-semibold text-white">New Research Proposal</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Project Title *
              </label>
              <input
                type="text"
                required
                minLength={4}
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Federated Learning for Medical Imaging"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Research Domain *
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.domain}
                onChange={(e) => setForm({ ...form, domain: e.target.value })}
                placeholder="e.g., Healthcare AI, NLP, Cybersecurity"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Abstract * (min 20 characters)
            </label>
            <textarea
              required
              minLength={20}
              rows={3}
              value={form.abstract}
              onChange={(e) => setForm({ ...form, abstract: e.target.value })}
              placeholder="Summarize the research goal, proposed system, and expected contribution..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Problem Statement * (min 15 characters)
            </label>
            <textarea
              required
              minLength={15}
              rows={2}
              value={form.problem_statement}
              onChange={(e) => setForm({ ...form, problem_statement: e.target.value })}
              placeholder="Describe the concrete gap or limitation in existing academic work..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Methodology (Optional)
              </label>
              <textarea
                rows={2}
                value={form.methodology}
                onChange={(e) => setForm({ ...form, methodology: e.target.value })}
                placeholder="Algorithms, datasets, evaluation metrics (e.g., F1, RMSE, baseline comparison)..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Keywords (Optional, comma-separated)
              </label>
              <input
                type="text"
                value={form.keywords}
                onChange={(e) => setForm({ ...form, keywords: e.target.value })}
                placeholder="nlp, tfidf, similarity, evaluation"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3">
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 cursor-pointer"
            >
              {submitting ? "Submitting & Analyzing..." : "Submit & Run AI Analysis"}
            </button>
          </div>
        </form>
      )}

      <div className="flex items-center gap-3">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search projects by title or domain..."
          className="w-full max-w-sm rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
        />
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading projects...
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
          {projects.length === 0
            ? "No projects found yet. Click '+ Submit New Project' to create your first proposal."
            : "No projects match your search query."}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {filtered.map((proj) => (
            <div
              key={proj.id}
              className="rounded-xl border border-slate-800 bg-slate-900 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
            >
              <div className="space-y-1.5 min-w-0">
                <Link
                  to={`/projects/${proj.id}`}
                  className="text-lg font-semibold text-blue-400 hover:text-blue-300 block truncate"
                >
                  {proj.title}
                </Link>
                <div className="text-xs text-slate-400">
                  Domain: <span className="text-slate-200">{proj.domain}</span> &middot; Status:{" "}
                  <span className="text-slate-200">{proj.status}</span>
                </div>
                <p className="text-sm text-slate-300 line-clamp-2">{proj.abstract}</p>
              </div>

              <div className="flex flex-wrap sm:flex-col items-start sm:items-end gap-2 shrink-0">
                <div className="flex gap-2 text-xs">
                  <span className="rounded bg-blue-500/15 px-2.5 py-1 text-blue-300">
                    Novelty: {proj.novelty_score ?? "—"}%
                  </span>
                  <span className="rounded bg-amber-500/15 px-2.5 py-1 text-amber-300">
                    Overlap: {proj.duplication_score ?? "—"}%
                  </span>
                </div>
                <div className="flex gap-2">
                  <Link
                    to={`/projects/${proj.id}`}
                    className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-700"
                  >
                    Inspect
                  </Link>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(proj)}
                    className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 cursor-pointer"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <DeleteConfirmationModal
        open={Boolean(deleteTarget)}
        itemType="Project"
        itemName={deleteTarget?.title}
        impactText="Linked reports for this project will also be deleted. Uploaded paper analyses and feedback linked to the project will be preserved but detached from it."
        loading={deleting}
        onCancel={() => !deleting && setDeleteTarget(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
