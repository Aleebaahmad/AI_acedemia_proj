import { useEffect, useState } from "react";
import { feedbackApi, projectsApi } from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function FeedbackPage() {
  const { user } = useAuth();
  const [coordinatorAnalytics, setCoordinatorAnalytics] = useState(null);
  const [items, setItems] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [projects, setProjects] = useState([]);
  const [form, setForm] = useState({
    project_id: "",
    category: "general",
    rating: 5,
    comment: "",
  });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    Promise.all([feedbackApi.list(), feedbackApi.analytics(), projectsApi.list()])
      .then(([fbList, analyticsData, projList]) => {
        setItems(fbList);
        setAnalytics(analyticsData);
        setProjects(projList);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));

    if (["coordinator", "administrator", "admin"].includes(user?.role)) {
      feedbackApi
        .coordinatorAnalytics()
        .then(setCoordinatorAnalytics)
        .catch((err) => setError((previous) => previous || err.message));
    }
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      const created = await feedbackApi.submit({
        project_id: form.project_id ? Number(form.project_id) : null,
        category: form.category,
        rating: Number(form.rating),
        comment: form.comment,
      });
      setItems((prev) => [created, ...prev]);
      const refreshedAnalytics = await feedbackApi.analytics();
      setAnalytics(refreshedAnalytics);
      setForm({ project_id: "", category: "general", rating: 5, comment: "" });
      setSuccess("Feedback saved.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Researcher &amp; Advisor Feedback</h1>
        <p className="mt-1 text-sm text-slate-400">
          Record qualitative review notes on novelty assessments, duplication matches, or platform
          usability. Linked project notes are automatically included in generated reports.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}
      {success && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-300">
          {success}
        </div>
      )}

      {coordinatorAnalytics && (
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-sm font-semibold text-white">Coordinator Voice Alerts</h2>
          <p className="mt-1 text-xs text-slate-400">{coordinatorAnalytics.anonymisation}</p>
          {coordinatorAnalytics.alerts.length === 0 ? (
            <p className="mt-3 text-sm text-slate-400">No sustained negative trend meets the configured thresholds.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {coordinatorAnalytics.alerts.map((alert, index) => (
                <div key={`${alert.aspect}-${index}`} className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3">
                  <div className="flex justify-between gap-3 text-xs"><span className="font-semibold text-amber-300">{alert.severity.toUpperCase()} · {alert.aspect}</span></div>
                  <p className="mt-1 text-sm text-slate-200">{alert.trend}</p>
                  <p className="mt-1 text-xs text-slate-400">{alert.recommended_coordinator_attention}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4"
      >
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Project (Optional)
            </label>
            <select
              value={form.project_id}
              onChange={(e) => setForm({ ...form, project_id: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="">General Platform</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Category</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="general">General</option>
              <option value="novelty">Novelty Scoring</option>
              <option value="duplication">Duplication Check</option>
              <option value="paper">Paper Analysis</option>
              <option value="ui">UI / UX</option>
              <option value="supervisor">Supervisor Availability</option>
              <option value="topic">Topic Clarity</option>
              <option value="workload">Workload</option>
              <option value="facilities">Facilities</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Rating (1–5)</label>
            <select
              value={form.rating}
              onChange={(e) => setForm({ ...form, rating: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              {[5, 4, 3, 2, 1].map((r) => (
                <option key={r} value={r}>
                  {r} / 5
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">Review Comment *</label>
          <textarea
            required
            minLength={3}
            rows={3}
            value={form.comment}
            onChange={(e) => setForm({ ...form, comment: e.target.value })}
            placeholder="Record advisor review notes, methodology suggestions, or evaluation feedback..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 cursor-pointer"
          >
            {submitting ? "Submitting..." : "Save Feedback"}
          </button>
        </div>
      </form>

      {analytics && analytics.feedback_count > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-sm font-semibold text-white">Sentiment Distribution</h2>
            <p className="mt-1 text-xs text-slate-400">{analytics.summary}</p>
            <div className="mt-4 space-y-3">
              {Object.entries(analytics.sentiment_distribution).map(([label, count]) => (
                <div key={label}>
                  <div className="flex justify-between text-xs text-slate-300 mb-1"><span className="capitalize">{label}</span><span>{count}</span></div>
                  <div className="h-2 rounded bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-blue-500"
                      style={{ width: `${analytics.feedback_count ? (count / analytics.feedback_count) * 100 : 0}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-sm font-semibold text-white">Aspect Sentiment</h2>
            <div className="mt-4 space-y-2">
              {Object.entries(analytics.aspect_distribution).map(([aspect, values]) => (
                <div key={aspect} className="flex items-center justify-between rounded-lg bg-slate-950 px-3 py-2 text-xs">
                  <span className="text-slate-300">{aspect}</span>
                  <span className="text-slate-400">+{values.positive || 0} / -{values.negative || 0} / ={values.neutral || 0}</span>
                </div>
              ))}
              {Object.keys(analytics.aspect_distribution).length === 0 && (
                <p className="text-xs text-slate-500">No named aspects detected in the current feedback.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading feedback history...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
          No feedback entries recorded yet.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-1.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="rounded bg-slate-800 px-2 py-0.5 font-medium text-blue-300">
                  {item.category}
                </span>
                <span className="text-amber-300 font-semibold">Rating: {item.rating}/5</span>
              </div>
              <p className="text-sm text-slate-200">{item.comment}</p>
              <div className="text-[11px] text-slate-500">
                {new Date(item.created_at).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
