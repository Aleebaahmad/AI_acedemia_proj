import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { projectsApi, reportsApi } from "../services/api";

const JOURNEY_STEPS = [
  { key: "submitted", label: "Proposal Submitted" },
  { key: "analyzed", label: "AI Analyzed" },
  { key: "in_review", label: "Faculty Review" },
  { key: "approved", label: "Approved" },
  { key: "development", label: "Development" },
  { key: "completed", label: "Completed" },
];

function getStepIndex(proj) {
  if (!proj) return 0;
  if (proj.status === "completed") return 5;
  if (proj.status === "development" || proj.status === "final_submission") return 4;
  if (proj.review_status === "approved" || proj.status === "approved") return 3;
  if (proj.review_status === "in_review" || proj.review_status === "revision_requested") return 2;
  if (proj.novelty_score !== null && proj.novelty_score !== undefined) return 1;
  return 0;
}

export default function ProjectDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [revisions, setRevisions] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [notes, setNotes] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({});
  const [updateForm, setUpdateForm] = useState({
    update_type: "update",
    title: "",
    content: "",
    progress_percent: "",
  });
  const [postingUpdate, setPostingUpdate] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      projectsApi.get(id),
      projectsApi.revisions(id).catch(() => []),
      projectsApi.reviews(id).catch(() => []),
      projectsApi.supervisionNotes(id).catch(() => []),
      projectsApi.documents(id).catch(() => []),
    ])
      .then(([data, revData, reviewData, noteData, docData]) => {
        if (!active) return;
        setProject(data);
        setRevisions(revData);
        setReviews(reviewData);
        setNotes(noteData);
        setDocuments(docData);
        setEditForm({
          title: data.title,
          domain: data.domain,
          abstract: data.abstract,
          problem_statement: data.problem_statement,
          objectives: data.objectives || "",
          proposed_solution: data.proposed_solution || "",
          methodology: data.methodology || "",
          keywords: data.keywords || "",
          deadline: data.deadline || "",
          progress_percent: data.progress_percent ?? 0,
          change_note: "",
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
    setSuccess("");
    try {
      const updated = await projectsApi.analyze(id);
      setProject(updated);
      setSuccess("Re-analysis completed against the latest reference corpus.");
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
    setSuccess("");
    try {
      const updated = await projectsApi.update(id, {
        ...editForm,
        progress_percent: Number(editForm.progress_percent),
      });
      setProject(updated);
      const revData = await projectsApi.revisions(id).catch(() => []);
      setRevisions(revData);
      setEditing(false);
      setSuccess("Proposal updated and revision snapshot recorded.");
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

  const handlePostUpdate = async (e) => {
    e.preventDefault();
    setPostingUpdate(true);
    setError("");
    setSuccess("");
    try {
      const payload = {
        update_type: updateForm.update_type,
        title: updateForm.title.trim(),
        content: updateForm.content.trim(),
      };
      if (updateForm.progress_percent !== "") {
        payload.progress_percent = Number(updateForm.progress_percent);
      }
      const created = await projectsApi.submitUpdate(id, payload);
      setNotes((prev) => [created, ...prev]);
      if (created.progress_percent !== undefined) {
        setProject((prev) => ({ ...prev, progress_percent: created.progress_percent }));
      }
      setUpdateForm({ update_type: "update", title: "", content: "", progress_percent: "" });
      setSuccess("Progress update posted and your supervisor has been notified.");
    } catch (err) {
      setError(err.message);
    } finally {
      setPostingUpdate(false);
    }
  };

  if (loading) {
    return <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading FYP workspace...</div>;
  }
  if (!project) {
    return (
      <div className="space-y-4">
        <ErrorNotification message={error || "Project not found."} />
        <Link to="/projects" className="iq-btn-secondary">&larr; Back to My FYPs</Link>
      </div>
    );
  }

  const currentStep = getStepIndex(project);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <Link to="/projects" className="text-xs font-semibold text-[#376DB2] hover:underline">
            &larr; Back to My FYPs
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-[#193452]">{project.title}</h1>
            <StatusPill status={project.review_status || project.status} />
          </div>
          <p className="mt-1 text-xs text-[#738196]">
            {project.domain} &middot; {project.department || "Computer Science"} &middot; Version {project.version || 1}
            {project.deadline ? ` · Deadline: ${project.deadline}` : ""}
            {project.supervisor_name ? ` · Supervisor: ${project.supervisor_name}` : ""}
            {project.co_supervisor_name ? ` · Co-supervisor: ${project.co_supervisor_name}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setEditing((v) => !v)} className="iq-btn-secondary">
            {editing ? "Cancel Edit" : "Edit / Revise"}
          </button>
          <button type="button" onClick={handleReanalyze} disabled={busy} className="iq-btn-secondary">
            Re-run Analysis
          </button>
          <button type="button" onClick={handleGenerateReport} disabled={busy} className="iq-btn-primary">
            Generate Report
          </button>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {/* Project Journey Stepper */}
      <section className="iq-card p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-bold text-[#193452]">Project Journey</h2>
          <span className="text-xs font-semibold text-[#268B80]">{project.progress_percent ?? 0}% complete</span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          {JOURNEY_STEPS.map((step, idx) => {
            const done = idx <= currentStep;
            return (
              <div
                key={step.key}
                className={`rounded-xl border px-3 py-2.5 text-center text-xs font-semibold ${
                  done
                    ? "border-[#C4E7E2] bg-[#E8F5F3] text-[#19635B]"
                    : "border-[#E4EAF1] bg-[#F7F9FC] text-[#9AA6B8]"
                }`}
              >
                <div className="text-[10px] opacity-75">Step {idx + 1}</div>
                <div className="mt-0.5">{step.label}</div>
              </div>
            );
          })}
        </div>
      </section>

      {editing && (
        <form onSubmit={handleSaveEdit} className="iq-card p-5 sm:p-6 space-y-4">
          <h2 className="text-base font-bold text-[#193452]">Revise Proposal</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Title</label>
              <input required className="iq-input" value={editForm.title} onChange={(e) => setEditForm({ ...editForm, title: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Domain</label>
              <input required className="iq-input" value={editForm.domain} onChange={(e) => setEditForm({ ...editForm, domain: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="iq-label">Abstract</label>
            <textarea required rows={3} className="iq-input" value={editForm.abstract} onChange={(e) => setEditForm({ ...editForm, abstract: e.target.value })} />
          </div>
          <div>
            <label className="iq-label">Problem Statement</label>
            <textarea required rows={3} className="iq-input" value={editForm.problem_statement} onChange={(e) => setEditForm({ ...editForm, problem_statement: e.target.value })} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="iq-label">Objectives</label>
              <textarea rows={2} className="iq-input" value={editForm.objectives} onChange={(e) => setEditForm({ ...editForm, objectives: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Methodology</label>
              <textarea rows={2} className="iq-input" value={editForm.methodology} onChange={(e) => setEditForm({ ...editForm, methodology: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="iq-label">Deadline</label>
              <input type="date" className="iq-input" value={editForm.deadline} onChange={(e) => setEditForm({ ...editForm, deadline: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Progress (%)</label>
              <input type="number" min={0} max={100} className="iq-input" value={editForm.progress_percent} onChange={(e) => setEditForm({ ...editForm, progress_percent: e.target.value })} />
            </div>
            <div>
              <label className="iq-label">Revision Note</label>
              <input className="iq-input" value={editForm.change_note} onChange={(e) => setEditForm({ ...editForm, change_note: e.target.value })} placeholder="Summary of changes" />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setEditing(false)} className="iq-btn-secondary">Cancel</button>
            <button type="submit" disabled={busy} className="iq-btn-primary">Save Revision</button>
          </div>
        </form>
      )}

      {/* Proposal Details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <section className="iq-card p-5 space-y-2">
          <h2 className="text-sm font-bold text-[#193452]">Abstract</h2>
          <p className="text-sm text-[#243247] leading-relaxed whitespace-pre-wrap">{project.abstract}</p>
        </section>
        <section className="iq-card p-5 space-y-2">
          <h2 className="text-sm font-bold text-[#193452]">Problem Statement</h2>
          <p className="text-sm text-[#243247] leading-relaxed whitespace-pre-wrap">{project.problem_statement}</p>
        </section>
      </div>

      {/* AI Analysis Panel */}
      {project.analysis_summary ? (
        <AnalysisResultsPanel analysis={project.analysis_summary} />
      ) : (
        <div className="iq-card p-6 text-center text-sm text-[#738196] space-y-3">
          <p>Proposal was updated and needs re-analysis to refresh novelty and similarity evidence.</p>
          <button type="button" onClick={handleReanalyze} className="iq-btn-primary">Run AI Analysis</button>
        </div>
      )}

      {/* Faculty Review Decisions (Human-in-the-loop) */}
      <section className="iq-card p-5 space-y-3">
        <h2 className="text-base font-bold text-[#193452]">Faculty Review Decisions</h2>
        <p className="text-xs text-[#738196]">Human reviewer decisions are recorded separately from automated AI assessments.</p>
        {reviews.length === 0 ? (
          <p className="text-xs text-[#738196] py-2">No faculty decisions recorded yet.</p>
        ) : (
          <div className="space-y-2.5">
            {reviews.map((rev) => (
              <div key={rev.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-1.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-[#193452]">
                    {rev.reviewer_name} ({rev.reviewer_role}) &middot; Proposal v{rev.project_version}
                  </div>
                  <StatusPill status={rev.decision} />
                </div>
                <p className="text-[#243247]">{rev.reason}</p>
                {rev.comments && <p className="text-[#738196]">{rev.comments}</p>}
                <div className="text-[11px] text-[#9AA6B8]">
                  AI Snapshot at Review: Novelty {rev.ai_novelty_score ?? "—"}% &middot; Similarity {rev.ai_duplication_score ?? "—"}%
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Student Progress Update Form */}
      <form onSubmit={handlePostUpdate} className="iq-card p-5 space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold text-[#193452]">Submit Progress Update / Revision Response</h2>
            <p className="text-xs text-[#738196]">Share milestones or respond to faculty feedback. Assigned supervisors are notified automatically.</p>
          </div>
          {!project.supervisor_name && (
            <Link to="/fyp-supervisor-request" className="text-xs font-semibold text-[#268B80] hover:underline">
              Assign a Supervisor &rarr;
            </Link>
          )}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="iq-label">Update Type</label>
            <select className="iq-input py-2 text-xs" value={updateForm.update_type} onChange={(e) => setUpdateForm({ ...updateForm, update_type: e.target.value })}>
              <option value="update">Progress Update</option>
              <option value="submission">Milestone Submission</option>
              <option value="revision">Revision Response</option>
            </select>
          </div>
          <div>
            <label className="iq-label">Title *</label>
            <input required minLength={2} className="iq-input py-2 text-xs" value={updateForm.title} onChange={(e) => setUpdateForm({ ...updateForm, title: e.target.value })} placeholder="e.g., Completed dataset preprocessing" />
          </div>
          <div>
            <label className="iq-label">Progress % (optional)</label>
            <input type="number" min={0} max={100} className="iq-input py-2 text-xs" value={updateForm.progress_percent} onChange={(e) => setUpdateForm({ ...updateForm, progress_percent: e.target.value })} placeholder={String(project.progress_percent ?? 0)} />
          </div>
        </div>
        <div>
          <label className="iq-label">Update Details *</label>
          <textarea required minLength={5} rows={2} className="iq-input text-xs" value={updateForm.content} onChange={(e) => setUpdateForm({ ...updateForm, content: e.target.value })} placeholder="Summarize completed work, links, or responses to requested changes..." />
        </div>
        <div className="flex justify-end">
          <button type="submit" disabled={postingUpdate} className="iq-btn-accent text-xs py-2 px-4">
            {postingUpdate ? "Posting Update..." : "Post Progress Update"}
          </button>
        </div>
      </form>

      {/* Linked Uploaded Documents */}
      {documents.length > 0 && (
        <section className="iq-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#193452]">Linked Documents ({documents.length})</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            {documents.map((d) => (
              <div key={d.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 space-y-1">
                <div className="flex justify-between gap-2 font-semibold text-[#193452]">
                  <span className="truncate">{d.filename}</span>
                  <StatusPill status={`${d.duplication_score}% overlap`} />
                </div>
                <div className="text-[#738196]">{d.file_type.toUpperCase()} &middot; {d.word_count} words</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Supervision Notes & Revision History */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section className="iq-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#193452]">Supervision Notes &amp; Milestones</h2>
          {notes.length === 0 ? (
            <p className="text-xs text-[#738196]">No meeting notes or milestones added yet.</p>
          ) : (
            <ul className="space-y-2.5">
              {notes.map((n) => (
                <li key={n.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[#193452]">{n.title}</span>
                    <StatusPill status={n.status} />
                  </div>
                  <p className="text-[#243247]">{n.content}</p>
                  <div className="text-[11px] text-[#9AA6B8]">{n.note_type} &middot; {n.author_name}{n.due_date ? ` · Due ${n.due_date}` : ""}</div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="iq-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-[#193452]">Revision History</h2>
          {revisions.length === 0 ? (
            <p className="text-xs text-[#738196]">No version snapshots recorded yet.</p>
          ) : (
            <ul className="space-y-2.5">
              {revisions.map((r) => (
                <li key={r.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[#193452]">Version {r.version}: {r.change_note}</span>
                    <span className="text-[#9AA6B8]">{r.created_at ? new Date(r.created_at).toLocaleDateString() : ""}</span>
                  </div>
                  <div className="text-[#738196]">{r.title}</div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
