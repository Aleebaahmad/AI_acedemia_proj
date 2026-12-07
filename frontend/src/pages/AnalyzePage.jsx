import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { analysisApi, projectsApi } from "../services/api";

const INITIAL = {
  title: "",
  domain: "",
  abstract: "",
  problem_statement: "",
  methodology: "",
  keywords: "",
};

export default function AnalyzePage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await analysisApi.quick(form);
      setResult(res);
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
      <div>
        <h1 className="text-2xl font-bold text-white">AI Research Idea Analyzer</h1>
        <p className="mt-1 text-sm text-slate-400">
          Test an idea draft for duplication overlap, novelty readiness, and academic tone before
          saving it as a formal proposal.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      <form
        onSubmit={handleAnalyze}
        className="rounded-xl border border-slate-800 bg-slate-900 p-5 sm:p-6 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Proposed Title *
            </label>
            <input
              type="text"
              required
              minLength={4}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Automated Plagiarism & Novelty Detection in FYP Proposals"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Academic Domain *
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={form.domain}
              onChange={(e) => setForm({ ...form, domain: e.target.value })}
              placeholder="e.g., Natural Language Processing"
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
            placeholder="Describe your proposed research approach and objective..."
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
            placeholder="Explain the specific gap in prior literature or systems..."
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
              placeholder="Model pipeline, dataset, validation metrics..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Keywords (Optional)
            </label>
            <input
              type="text"
              value={form.keywords}
              onChange={(e) => setForm({ ...form, keywords: e.target.value })}
              placeholder="tfidf, cosine similarity, novelty"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-wrap justify-end gap-3">
          {result && (
            <button
              type="button"
              disabled={saving}
              onClick={handleSaveAsProject}
              className="rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-4 py-2 text-sm font-semibold text-emerald-300 hover:bg-emerald-500/25 cursor-pointer"
            >
              {saving ? "Saving..." : "Save as Research Project"}
            </button>
          )}
          <button
            type="submit"
            disabled={loading}
            className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 cursor-pointer"
          >
            {loading ? "Analyzing..." : "Analyze Research Idea"}
          </button>
        </div>
      </form>

      {result && (
        <p className="rounded-lg border border-slate-800 bg-slate-900/70 px-4 py-3 text-xs text-slate-400">
          Scores are transparent heuristic estimates based on this application&apos;s TF-IDF, lexical, and academic-structure rules, not scientific validation or legal plagiarism findings.
        </p>
      )}
      <AnalysisResultsPanel analysis={result} />
    </div>
  );
}
