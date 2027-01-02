import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MetricBar } from "../components/Charts";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function SupervisionWorkspacePage() {
  const [proposals, setProposals] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [notes, setNotes] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [progressValue, setProgressValue] = useState(0);
  const [statusValue, setStatusValue] = useState("development");
  const [form, setForm] = useState({
    note_type: "meeting",
    title: "",
    content: "",
    status: "open",
    due_date: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [updatingProgress, setUpdatingProgress] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    facultyApi
      .proposals()
      .then((rows) => {
        setProposals(rows);
        if (rows.length > 0) {
          setSelectedId(String(rows[0].id));
          setProgressValue(rows[0].progress_percent ?? 0);
          setStatusValue(rows[0].status || "development");
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setNotes([]);
      setDocuments([]);
      return;
    }
    const found = proposals.find((p) => String(p.id) === String(selectedId));
    if (found) {
      setProgressValue(found.progress_percent ?? 0);
      setStatusValue(found.status || "development");
    }
    Promise.all([
      facultyApi.notes(selectedId),
      facultyApi.projectDocuments(selectedId).catch(() => []),
    ])
      .then(([noteRows, docRows]) => {
        setNotes(noteRows);
        setDocuments(docRows);
      })
      .catch((err) => setError(err.message));
  }, [selectedId, proposals]);

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!selectedId) return;
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const created = await facultyApi.addNote(selectedId, form);
      setNotes((prev) => [created, ...prev]);
      setForm({ note_type: "meeting", title: "", content: "", status: "open", due_date: "" });
      setSuccess("Supervision feedback saved and student notified.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleUpdateNoteStatus = async (noteId, nextStatus) => {
    setError("");
    try {
      const updated = await facultyApi.updateNote(selectedId, noteId, { status: nextStatus });
      setNotes((prev) => prev.map((n) => (n.id === noteId ? updated : n)));
      setSuccess(`Marked item as ${nextStatus}.`);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateProgress = async (e) => {
    e.preventDefault();
    setUpdatingProgress(true);
    setError("");
    setSuccess("");
    try {
      const updated = await facultyApi.updateProgress(selectedId, {
        progress_percent: Number(progressValue),
        status: statusValue,
      });
      setProposals((prev) =>
        prev.map((p) =>
          String(p.id) === String(selectedId)
            ? { ...p, progress_percent: updated.progress_percent, status: updated.status, review_status: updated.review_status }
            : p
        )
      );
      setSuccess(`Updated project progress to ${updated.progress_percent}% (${updated.status}).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdatingProgress(false);
    }
  };

  const activeProject = proposals.find((p) => String(p.id) === String(selectedId));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Supervision Workspace</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Track milestones, review student updates and submitted documents, request revisions, and monitor progress.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading workspace...</div>
      ) : proposals.length === 0 ? (
        <div className="iq-card p-10 text-center space-y-2">
          <div className="text-base font-bold text-[#193452]">No projects assigned yet</div>
          <p className="text-xs text-[#738196]">Accept incoming supervision requests to track student progress here.</p>
          <Link to="/faculty/requests" className="iq-btn-primary inline-flex text-xs py-2 px-4 mt-2">
            Open Supervision Requests
          </Link>
        </div>
      ) : (
        <>
          <div className="iq-card p-5 space-y-4">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="flex-1 min-w-[240px]">
                <label className="iq-label" htmlFor="sup-proj">Select Student Project</label>
                <select id="sup-proj" className="iq-input max-w-xl" value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
                  {proposals.map((p) => (
                    <option key={p.id} value={p.id}>{p.title} ({p.owner_name || "Student"})</option>
                  ))}
                </select>
              </div>
              {activeProject && (
                <Link to={`/projects/${activeProject.id}`} className="iq-btn-secondary text-xs py-2">
                  Open Full Proposal &rarr;
                </Link>
              )}
            </div>

            {activeProject && (
              <form onSubmit={handleUpdateProgress} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end pt-3 border-t border-[#E4EAF1]">
                <div className="md:col-span-5">
                  <MetricBar label="Current Progress" value={progressValue} color="#268B80" />
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={progressValue}
                    onChange={(e) => setProgressValue(Number(e.target.value))}
                    className="w-full mt-2 accent-[#268B80]"
                  />
                </div>
                <div className="md:col-span-4">
                  <label className="iq-label">Lifecycle Status</label>
                  <select className="iq-input py-2 text-xs" value={statusValue} onChange={(e) => setStatusValue(e.target.value)}>
                    <option value="in_review">In Review</option>
                    <option value="revision_requested">Revision Requested</option>
                    <option value="approved">Approved</option>
                    <option value="development">Development</option>
                    <option value="final_submission">Final Submission</option>
                    <option value="completed">Completed</option>
                  </select>
                </div>
                <div className="md:col-span-3">
                  <button type="submit" disabled={updatingProgress} className="iq-btn-accent w-full py-2 text-xs">
                    {updatingProgress ? "Updating..." : "Update Progress"}
                  </button>
                </div>
              </form>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-5 space-y-5">
              <form onSubmit={handleAddNote} className="iq-card p-5 space-y-3.5">
                <h2 className="text-base font-bold text-[#193452]">Add Feedback / Milestone</h2>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="iq-label">Type</label>
                    <select className="iq-input" value={form.note_type} onChange={(e) => setForm({ ...form, note_type: e.target.value })}>
                      <option value="meeting">Meeting Note</option>
                      <option value="milestone">Milestone</option>
                      <option value="action">Action Item</option>
                      <option value="revision">Revision Request</option>
                    </select>
                  </div>
                  <div>
                    <label className="iq-label">Status</label>
                    <select className="iq-input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                      <option value="open">Open</option>
                      <option value="completed">Completed</option>
                      <option value="reviewed">Reviewed</option>
                      <option value="overdue">Overdue</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="iq-label">Title *</label>
                  <input required className="iq-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., Week 4 Dataset Review" />
                </div>
                <div>
                  <label className="iq-label">Details / Feedback *</label>
                  <textarea required rows={3} className="iq-input" value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} />
                </div>
                <div>
                  <label className="iq-label">Due Date (Optional)</label>
                  <input type="date" className="iq-input" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
                </div>
                <button type="submit" disabled={saving} className="iq-btn-primary w-full">
                  {saving ? "Saving..." : "Save & Notify Student"}
                </button>
              </form>

              {/* Linked Uploaded Documents */}
              <section className="iq-card p-5 space-y-3">
                <h2 className="text-sm font-bold text-[#193452]">Submitted Documents ({documents.length})</h2>
                {documents.length === 0 ? (
                  <p className="text-xs text-[#738196]">No documents linked to this project yet.</p>
                ) : (
                  <ul className="space-y-2 text-xs">
                    {documents.map((d) => (
                      <li key={d.id} className="rounded-lg bg-[#F7F9FC] border border-[#E4EAF1] p-3 space-y-1">
                        <div className="flex justify-between gap-2 font-semibold text-[#193452]">
                          <span className="truncate">{d.filename}</span>
                          <StatusPill status={`${d.duplication_score}% overlap`} />
                        </div>
                        <div className="text-[#738196]">
                          {d.file_type.toUpperCase()} &middot; {d.word_count} words &middot; {d.detected_sections?.length || 0} sections
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>

            <section className="iq-card p-5 lg:col-span-7 space-y-3">
              <h2 className="text-base font-bold text-[#193452]">Progress Timeline &amp; Updates ({notes.length})</h2>
              {notes.length === 0 ? (
                <p className="text-xs text-[#738196] py-4">No milestones or student updates recorded yet.</p>
              ) : (
                <div className="space-y-3">
                  {notes.map((n) => (
                    <div key={n.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 text-xs space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#193452]">{n.title}</span>
                        <StatusPill status={n.status} />
                      </div>
                      <p className="text-[#243247] leading-relaxed">{n.content}</p>
                      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#E4EAF1]">
                        <span className="text-[11px] text-[#9AA6B8]">
                          <span className="capitalize">{n.note_type}</span> &middot; {n.author_name} {n.due_date ? `· Due ${n.due_date}` : ""}
                        </span>
                        <div className="flex gap-2">
                          {n.status !== "reviewed" && (
                            <button
                              type="button"
                              onClick={() => handleUpdateNoteStatus(n.id, "reviewed")}
                              className="text-[11px] font-semibold text-[#376DB2] hover:underline cursor-pointer"
                            >
                              Mark Reviewed
                            </button>
                          )}
                          {n.status !== "completed" && (
                            <button
                              type="button"
                              onClick={() => handleUpdateNoteStatus(n.id, "completed")}
                              className="text-[11px] font-semibold text-[#166534] hover:underline cursor-pointer"
                            >
                              Mark Completed
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
