import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { IconSparkle } from "../components/Icons";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { analysisApi, projectsApi } from "../services/api";

const INITIAL = {
  title: "",
  domain: "",
  department: "Computer Science",
  academic_year: "2026",
  abstract: "",
  problem_statement: "",
  objectives: "",
  proposed_solution: "",
  methodology: "",
  keywords: "",
};

export default function NoveltyCheckerPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const res = await analysisApi.quick(form);
      setResult(res);
      setSuccess("Novelty and similarity assessment completed.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveAsProject = async () => {
    setSaving(true);
    setError("");
    try {
      const created = await projectsApi.create(form);
      navigate(`/projects/${created.id}`);
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 rounded-full bg-[#EEF4FB] border border-[#D4E2F3] px-2.5 py-0.5 text-[11px] font-semibold text-[#376DB2] mb-2">
            <IconSparkle className="h-3.5 w-3.5" />
            AI Novelty Intelligence
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">FYP Novelty Checker</h1>
          <p className="mt-1 text-sm text-[#738196]">
            Submit a structured FYP proposal to inspect novelty evidence, closest matches, common
            concepts, overlapping objectives, distinctive aspects, and improvement guidance.
          </p>
        </div>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      <form onSubmit={handleAnalyze} className="iq-card p-5 sm:p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="iq-label" htmlFor="nc-title">Project Title *</label>
            <input
              id="nc-title"
              type="text"
              required
              minLength={4}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Federated Learning for Privacy-Preserving Medical Diagnostics"
              className="iq-input"
            />
          </div>
          <div>
            <label className="iq-label" htmlFor="nc-domain">Research Domain *</label>
            <input
              id="nc-domain"
              type="text"
              required
              minLength={2}
              value={form.domain}
              onChange={(e) => setForm({ ...form, domain: e.target.value })}
              placeholder="e.g., Healthcare AI, NLP, Cybersecurity"
              className="iq-input"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="iq-label" htmlFor="nc-dept">Department</label>
            <input
              id="nc-dept"
              type="text"
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
              className="iq-input"
            />
          </div>
          <div>
            <label className="iq-label" htmlFor="nc-year">Academic Year</label>
            <input
              id="nc-year"
              type="text"
              value={form.academic_year}
              onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
              className="iq-input"
            />
          </div>
          <div>
            <label className="iq-label" htmlFor="nc-kw">Keywords</label>
            <input
              id="nc-kw"
              type="text"
              value={form.keywords}
              onChange={(e) => setForm({ ...form, keywords: e.target.value })}
              placeholder="federated learning, privacy, CNN"
              className="iq-input"
            />
          </div>
        </div>

        <div>
          <label className="iq-label" htmlFor="nc-abstract">Abstract *</label>
          <textarea
            id="nc-abstract"
            required
            minLength={20}
            rows={4}
            value={form.abstract}
            onChange={(e) => setForm({ ...form, abstract: e.target.value })}
            placeholder="Summarize the context, motivation, approach, and expected contribution (at least 20 characters)..."
            className="iq-input"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="iq-label" htmlFor="nc-problem">Problem Statement *</label>
            <textarea
              id="nc-problem"
              required
              minLength={15}
              rows={3}
              value={form.problem_statement}
              onChange={(e) => setForm({ ...form, problem_statement: e.target.value })}
              placeholder="Define the specific academic or real-world problem being addressed..."
              className="iq-input"
            />
          </div>
          <div>
            <label className="iq-label" htmlFor="nc-objectives">Objectives</label>
            <textarea
              id="nc-objectives"
              rows={3}
              value={form.objectives}
              onChange={(e) => setForm({ ...form, objectives: e.target.value })}
              placeholder="List the measurable objectives of your FYP..."
              className="iq-input"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="iq-label" htmlFor="nc-solution">Proposed Solution</label>
            <textarea
              id="nc-solution"
              rows={3}
              value={form.proposed_solution}
              onChange={(e) => setForm({ ...form, proposed_solution: e.target.value })}
              placeholder="Describe how your solution addresses the problem differently from prior work..."
              className="iq-input"
            />
          </div>
          <div>
            <label className="iq-label" htmlFor="nc-method">Methodology</label>
            <textarea
              id="nc-method"
              rows={3}
              value={form.methodology}
              onChange={(e) => setForm({ ...form, methodology: e.target.value })}
              placeholder="Specify datasets, models, evaluation metrics (e.g., F1, AUC, RMSE), and baselines..."
              className="iq-input"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#E4EAF1]">
          <p className="text-xs text-[#738196]">
            Results explain similarity and readiness evidence — final decisions remain with faculty reviewers.
          </p>
          <div className="flex flex-wrap gap-2.5">
            {result && (
              <button
                type="button"
                onClick={handleSaveAsProject}
                disabled={saving}
                className="iq-btn-accent"
              >
                {saving ? "Saving Proposal..." : "Save as My FYP Proposal"}
              </button>
            )}
            <button type="submit" disabled={loading} className="iq-btn-primary">
              <IconSparkle className="h-4 w-4" />
              {loading ? "Analyzing Proposal..." : "Run Novelty Check"}
            </button>
          </div>
        </div>
      </form>

      {result && <AnalysisResultsPanel analysis={result} />}
    </div>
  );
}
