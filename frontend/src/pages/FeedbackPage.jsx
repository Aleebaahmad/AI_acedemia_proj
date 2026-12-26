import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { isDeptManager, isFacultyUser } from "../components/ProtectedRoute";
import { DonutSummary, HorizontalBarChart } from "../components/Charts";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { IconMessage, IconShield } from "../components/Icons";
import { feedbackApi, projectsApi } from "../services/api";

export default function FeedbackPage() {
  const { user } = useAuth();
  const deptManager = isDeptManager(user);
  const faculty = isFacultyUser(user);

  const [coordinatorAnalytics, setCoordinatorAnalytics] = useState(null);
  const [items, setItems] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState({
    project_id: "",
    category: "general",
    language: "english",
    is_anonymous: true,
    rating: 5,
    comment: "",
  });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const tasks = [
      feedbackApi.list(),
      feedbackApi.analytics(),
      projectsApi.list(),
    ];
    if (deptManager) tasks.push(feedbackApi.coordinatorAnalytics());

    Promise.all(tasks)
      .then(([fbList, analyticsData, projList, coordData]) => {
        setItems(fbList);
        setAnalytics(analyticsData);
        setProjects(projList);
        if (coordData) setCoordinatorAnalytics(coordData);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [deptManager]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      const created = await feedbackApi.submit({
        project_id: form.project_id ? Number(form.project_id) : null,
        category: form.category,
        language: form.language,
        is_anonymous: form.is_anonymous,
        rating: Number(form.rating),
        comment: form.comment,
      });
      setItems((prev) => [created, ...prev]);
      const refreshed = await feedbackApi.analytics();
      setAnalytics(refreshed);
      if (deptManager) {
        const coord = await feedbackApi.coordinatorAnalytics().catch(() => null);
        if (coord) setCoordinatorAnalytics(coord);
      }
      setForm({ project_id: "", category: "general", language: "english", is_anonymous: true, rating: 5, comment: "" });
      setSuccess("Your anonymous Student Voice feedback has been recorded securely.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const coordSent = coordinatorAnalytics?.sentiment_distribution || {};

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#E8F5F3] border border-[#C4E7E2] px-2.5 py-0.5 text-[11px] font-semibold text-[#19635B] mb-2">
          <IconMessage className="h-3.5 w-3.5" />
          {deptManager ? "Aggregated Intelligence" : "Anonymous Feedback"}
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
          {deptManager ? "Student Voice Intelligence" : "Student Voice"}
        </h1>
        <p className="mt-1 text-sm text-[#738196]">
          {deptManager
            ? "Aggregated sentiment, aspect breakdown, and trend alerts with privacy thresholds — no student identities are exposed."
            : "Share honest feedback in English or Roman Urdu. Individual submissions are never exposed to supervisors or other students."}
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {/* Coordinator / HOD / Admin Aggregated Intelligence */}
      {deptManager && coordinatorAnalytics && (
        <div className="space-y-5">
          <div className="rounded-xl border border-[#C4E7E2] bg-[#E8F5F3] px-4 py-3 text-xs text-[#19635B] flex items-start gap-2.5">
            <IconShield className="h-4 w-4 shrink-0 mt-0.5" />
            <div>
              <strong>Privacy Protection:</strong> {coordinatorAnalytics.anonymisation}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-4">
              <h2 className="text-sm font-bold text-[#193452]">Sentiment Distribution</h2>
              <DonutSummary
                centerValue={String(coordinatorAnalytics.feedback_count || 0)}
                centerLabel="Submissions"
                segments={[
                  { label: "Positive", value: coordSent.positive || 0, color: "#268B80" },
                  { label: "Neutral", value: coordSent.neutral || 0, color: "#9AA6B8" },
                  { label: "Mixed", value: coordSent.mixed || 0, color: "#D97706" },
                  { label: "Negative", value: coordSent.negative || 0, color: "#B91C1C" },
                ]}
              />
            </section>

            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Category Breakdown</h2>
              <HorizontalBarChart
                items={Object.entries(coordinatorAnalytics.category_distribution || {}).map(([k, v]) => ({
                  label: k.replace(/_/g, " "),
                  value: v,
                }))}
                color="#376DB2"
                emptyText="No feedback categories recorded yet."
              />
            </section>
          </div>

          {coordinatorAnalytics.aspect_distribution && Object.keys(coordinatorAnalytics.aspect_distribution).length > 0 && (
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Aspect-Based Sentiment</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {Object.entries(coordinatorAnalytics.aspect_distribution).map(([aspect, stats]) => (
                  <div key={aspect} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 text-xs space-y-1.5">
                    <div className="font-bold text-[#193452]">{aspect}</div>
                    <div className="flex flex-wrap gap-2 text-[11px]">
                      <span className="text-[#166534]">Pos: {stats.positive || 0}</span>
                      <span className="text-[#92400E]">Mix: {stats.mixed || 0}</span>
                      <span className="text-[#5B6B82]">Neu: {stats.neutral || 0}</span>
                      <span className="text-[#991B1B]">Neg: {stats.negative || 0}</span>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Negative Trend Alerts</h2>
            {!coordinatorAnalytics.alerts?.length ? (
              <p className="text-xs text-[#738196]">No sustained negative trends exceed the alert thresholds.</p>
            ) : (
              <div className="space-y-2.5">
                {coordinatorAnalytics.alerts.map((alert, idx) => (
                  <div key={idx} className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-4 text-xs text-[#991B1B] space-y-1">
                    <div className="font-bold uppercase">{alert.severity} &middot; {alert.aspect}</div>
                    <p>{alert.trend}</p>
                    <p className="text-[#7F1D1D]">{alert.recommended_coordinator_attention}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {/* Student Anonymous Submission Form */}
      {!faculty && (
        <form onSubmit={handleSubmit} className="iq-card p-5 sm:p-6 space-y-4">
          <div className="flex items-center justify-between gap-2 border-b border-[#E4EAF1] pb-3">
            <h2 className="text-base font-bold text-[#193452]">Submit Anonymous Feedback</h2>
            <span className="iq-badge bg-[#E8F5F3] text-[#19635B] border border-[#C4E7E2]">Protected &amp; Private</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="iq-label">Category</label>
              <select className="iq-input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                <option value="general">General Experience</option>
                <option value="supervisor">Supervision</option>
                <option value="topic">Topic &amp; Scope</option>
                <option value="assessment">Assessment &amp; Grading</option>
                <option value="workload">Workload</option>
                <option value="facilities">Facilities &amp; Labs</option>
                <option value="novelty">Novelty Checker</option>
                <option value="duplication">Duplication Detector</option>
                <option value="ui">Platform Usability</option>
              </select>
            </div>
            <div>
              <label className="iq-label">Language</label>
              <select className="iq-input" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })}>
                <option value="english">English</option>
                <option value="roman_urdu">Roman Urdu</option>
                <option value="mixed">English + Roman Urdu</option>
              </select>
            </div>
            <div>
              <label className="iq-label">Rating (1–5)</label>
              <select className="iq-input" value={form.rating} onChange={(e) => setForm({ ...form, rating: Number(e.target.value) })}>
                <option value={5}>5 — Excellent</option>
                <option value={4}>4 — Good</option>
                <option value={3}>3 — Neutral</option>
                <option value={2}>2 — Needs Improvement</option>
                <option value={1}>1 — Poor</option>
              </select>
            </div>
          </div>

          <div>
            <label className="iq-label">Related Project (Optional)</label>
            <select className="iq-input" value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
              <option value="">General (not linked to a specific FYP)</option>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </select>
          </div>

          <div>
            <label className="iq-label">Your Feedback (English or Roman Urdu) *</label>
            <textarea
              required
              minLength={3}
              rows={3}
              className="iq-input"
              value={form.comment}
              onChange={(e) => setForm({ ...form, comment: e.target.value })}
              placeholder="e.g., The supervisor feedback was helpful and clear / Ustado ka behavior bht achha hai..."
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs text-[#738196]">
              Only you can see your submission history. Supervisors never see individual feedback.
            </span>
            <button type="submit" disabled={submitting} className="iq-btn-primary">
              {submitting ? "Submitting..." : "Submit Anonymously"}
            </button>
          </div>
        </form>
      )}

      {/* Personal History (never includes other students' submissions) */}
      {!loading && !faculty && (
        <section className="iq-card p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-[#193452]">My Submissions ({items.length})</h2>
            {analytics && <span className="text-xs text-[#738196]">{analytics.summary}</span>}
          </div>
          {items.length === 0 ? (
            <p className="text-xs text-[#738196]">You have not submitted any feedback yet.</p>
          ) : (
            <div className="divide-y divide-[#E4EAF1]">
              {items.map((item) => (
                <div key={item.id} className="py-3 text-xs space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[#193452] capitalize">
                      {item.category} &middot; {item.rating}/5 &middot; {(item.language || "english").replace(/_/g, " ")}
                    </span>
                    <span className="text-[#9AA6B8]">{new Date(item.created_at).toLocaleString()}</span>
                  </div>
                  <p className="text-[#243247]">{item.comment}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
