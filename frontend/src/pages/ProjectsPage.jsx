import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { isFacultyUser } from "../components/ProtectedRoute";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { StatusPill } from "../components/ScoreBadge";
import { IconFolder, IconSearch, IconSparkle, IconUserCheck } from "../components/Icons";
import { projectsApi } from "../services/api";

const INITIAL_FORM = {
  title: "",
  domain: "",
  department: "Computer Science",
  academic_year: "2026",
  abstract: "",
  problem_statement: "",
  objectives: "",
  proposed_solution: "",
  methodology: "",
  limitations: "",
  keywords: "",
  deadline: "",
};

export default function ProjectsPage() {
  const { user } = useAuth();
  const faculty = isFacultyUser(user);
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
    setSuccess("");
    try {
      const created = await projectsApi.create(form);
      setProjects((prev) => [created, ...prev]);
      setForm(INITIAL_FORM);
      setShowForm(false);
      setSuccess(`Submitted and analyzed “${created.title}”.`);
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
      setSuccess(`“${deleteTarget.title}” was deleted.`);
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
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
            {faculty ? "My Departmental Proposals" : "My FYPs"}
          </h1>
          <p className="mt-1 text-sm text-[#738196]">
            Track proposals from initial submission through novelty analysis, faculty review, and completion.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          {!faculty && (
            <Link to="/fyp-supervisor-request" className="iq-btn-secondary">
              <IconUserCheck className="h-4 w-4 text-[#268B80]" />
              Request Supervisor
            </Link>
          )}
          <button
            type="button"
            onClick={() => setShowForm((prev) => !prev)}
            className="iq-btn-primary"
          >
            {showForm ? "Cancel" : "+ New FYP Proposal"}
          </button>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {showForm && (
        <form onSubmit={handleCreate} className="iq-card p-5 sm:p-6 space-y-4">
          <div className="flex items-center gap-2 border-b border-[#E4EAF1] pb-3">
            <IconSparkle className="h-4 w-4 text-[#376DB2]" />
            <h2 className="text-base font-bold text-[#193452]">Submit New FYP Proposal</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Project Title *</label>
              <input required minLength={4} className="iq-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Concise descriptive FYP title" />
            </div>
            <div>
              <label className="iq-label">Research Domain *</label>
              <input required minLength={2} className="iq-input" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} placeholder="e.g., Healthcare AI, Cybersecurity" />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="iq-label">Department</label>
              <input className="iq-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Academic Year</label>
              <input className="iq-input" value={form.academic_year} onChange={(e) => setForm({ ...form, academic_year: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Target Deadline</label>
              <input type="date" className="iq-input" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="iq-label">Abstract *</label>
            <textarea required minLength={20} rows={3} className="iq-input" value={form.abstract} onChange={(e) => setForm({ ...form, abstract: e.target.value })} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Problem Statement *</label>
              <textarea required minLength={15} rows={3} className="iq-input" value={form.problem_statement} onChange={(e) => setForm({ ...form, problem_statement: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Objectives</label>
              <textarea rows={3} className="iq-input" value={form.objectives} onChange={(e) => setForm({ ...form, objectives: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Proposed Solution</label>
              <textarea rows={2} className="iq-input" value={form.proposed_solution} onChange={(e) => setForm({ ...form, proposed_solution: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Methodology</label>
              <textarea rows={2} className="iq-input" value={form.methodology} onChange={(e) => setForm({ ...form, methodology: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Known Limitations (Optional)</label>
              <input className="iq-input" value={form.limitations} onChange={(e) => setForm({ ...form, limitations: e.target.value })} placeholder="Helps identify future research directions" />
            </div>
            <div>
              <label className="iq-label">Keywords</label>
              <input className="iq-input" value={form.keywords} onChange={(e) => setForm({ ...form, keywords: e.target.value })} placeholder="comma-separated keywords" />
            </div>
          </div>
          <div className="flex justify-end gap-2.5 pt-2 border-t border-[#E4EAF1]">
            <button type="button" onClick={() => setShowForm(false)} className="iq-btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="iq-btn-primary">
              {submitting ? "Submitting & Analyzing..." : "Submit FYP Proposal"}
            </button>
          </div>
        </form>
      )}

      {/* Search Bar */}
      <div className="relative max-w-md">
        <IconSearch className="h-4 w-4 text-[#9AA6B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by title or domain..."
          className="iq-input pl-10"
        />
      </div>

      {/* List */}
      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading FYP proposals...</div>
      ) : filtered.length === 0 ? (
        <div className="iq-card p-10 text-center space-y-3">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#F7F9FC] border border-[#E4EAF1] text-[#738196]">
            <IconFolder className="h-6 w-6" />
          </div>
          <div className="text-base font-bold text-[#193452]">No FYPs found</div>
          <p className="text-sm text-[#738196]">Submit your first proposal or try the FYP Novelty Checker.</p>
          <div className="flex justify-center gap-2.5">
            <Link to="/novelty-checker" className="iq-btn-secondary">Open Novelty Checker</Link>
            <button type="button" onClick={() => setShowForm(true)} className="iq-btn-primary">+ New FYP Proposal</button>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((proj) => (
            <div key={proj.id} className="iq-card-hover p-5 flex flex-col justify-between gap-4">
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <Link to={`/projects/${proj.id}`} className="text-base font-bold text-[#193452] hover:text-[#376DB2] leading-snug">
                    {proj.title}
                  </Link>
                  <StatusPill status={proj.review_status || proj.status} />
                </div>
                <div className="text-xs text-[#738196]">
                  {proj.domain} &middot; {proj.academic_year || "2026"} &middot; v{proj.version || 1}
                </div>
                <p className="text-xs text-[#5B6B82] line-clamp-2 leading-relaxed">{proj.abstract}</p>
              </div>

              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-2 rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] p-2.5 text-center text-xs">
                  <div>
                    <div className="text-[#738196] text-[10px] uppercase">Novelty</div>
                    <div className="font-bold text-[#19635B]">{proj.novelty_score ?? "—"}%</div>
                  </div>
                  <div>
                    <div className="text-[#738196] text-[10px] uppercase">Similarity</div>
                    <div className="font-bold text-[#376DB2]">{proj.duplication_score ?? "—"}%</div>
                  </div>
                  <div>
                    <div className="text-[#738196] text-[10px] uppercase">Progress</div>
                    <div className="font-bold text-[#193452]">{proj.progress_percent ?? 0}%</div>
                  </div>
                </div>
                <div className="flex items-center justify-between text-xs pt-1">
                  <Link to={`/projects/${proj.id}`} className="font-semibold text-[#376DB2] hover:underline">
                    View Journey &amp; Analysis &rarr;
                  </Link>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(proj)}
                    className="font-semibold text-[#B91C1C] hover:underline cursor-pointer"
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
        itemName={deleteTarget?.title}
        itemType="FYP Proposal"
        impactText="Generated reports linked to this project will also be removed."
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
