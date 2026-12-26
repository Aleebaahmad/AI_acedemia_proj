import { useEffect, useState } from "react";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function SupervisionWorkspacePage() {
  const [proposals, setProposals] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [notes, setNotes] = useState([]);
  const [form, setForm] = useState({
    note_type: "meeting",
    title: "",
    content: "",
    status: "open",
    due_date: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    facultyApi
      .proposals()
      .then((rows) => {
        setProposals(rows);
        if (rows.length > 0) setSelectedId(String(rows[0].id));
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setNotes([]);
      return;
    }
    facultyApi
      .notes(selectedId)
      .then(setNotes)
      .catch((err) => setError(err.message));
  }, [selectedId]);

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
      setSuccess("Supervision note saved and student notified.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Supervision Workspace</h1>
        <p className="mt-1 text-sm text-[#738196]">Track meeting notes, milestones, revision items, and deadlines for assigned FYPs.</p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading workspace...</div>
      ) : proposals.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">No projects available in your supervision workspace yet.</div>
      ) : (
        <>
          <div className="iq-card p-4">
            <label className="iq-label" htmlFor="sup-proj">Select Student Project</label>
            <select id="sup-proj" className="iq-input max-w-xl" value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
              {proposals.map((p) => (
                <option key={p.id} value={p.id}>{p.title} ({p.owner_name || "Student"})</option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <form onSubmit={handleAddNote} className="iq-card p-5 lg:col-span-5 space-y-3.5 self-start">
              <h2 className="text-base font-bold text-[#193452]">Add Note / Milestone</h2>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="iq-label">Type</label>
                  <select className="iq-input" value={form.note_type} onChange={(e) => setForm({ ...form, note_type: e.target.value })}>
                    <option value="meeting">Meeting Note</option>
                    <option value="milestone">Milestone</option>
                    <option value="action">Action Item</option>
                    <option value="revision">Revision Track</option>
                  </select>
                </div>
                <div>
                  <label className="iq-label">Status</label>
                  <select className="iq-input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                    <option value="open">Open</option>
                    <option value="completed">Completed</option>
                    <option value="overdue">Overdue</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="iq-label">Title *</label>
                <input required className="iq-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g., Week 4 Dataset Review" />
              </div>
              <div>
                <label className="iq-label">Details *</label>
                <textarea required rows={3} className="iq-input" value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} />
              </div>
              <div>
                <label className="iq-label">Due Date (Optional)</label>
                <input type="date" className="iq-input" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
              </div>
              <button type="submit" disabled={saving} className="iq-btn-primary w-full">
                {saving ? "Saving..." : "Save Note"}
              </button>
            </form>

            <section className="iq-card p-5 lg:col-span-7 space-y-3">
              <h2 className="text-base font-bold text-[#193452]">Timeline ({notes.length})</h2>
              {notes.length === 0 ? (
                <p className="text-xs text-[#738196] py-4">No supervision notes added for this project yet.</p>
              ) : (
                <div className="space-y-3">
                  {notes.map((n) => (
                    <div key={n.id} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 text-xs space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#193452]">{n.title}</span>
                        <StatusPill status={n.status} />
                      </div>
                      <p className="text-[#243247] leading-relaxed">{n.content}</p>
                      <div className="text-[11px] text-[#9AA6B8]">
                        {n.note_type} &middot; {n.author_name} {n.due_date ? `· Due ${n.due_date}` : ""}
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
