import { useState } from "react";
import { IconBot, IconSparkle } from "../components/Icons";
import { ErrorNotification } from "../components/Notifications";
import { assistantApi } from "../services/api";

const MODES = [
  { value: "refine_topic", label: "Topic Refinement" },
  { value: "suggest_titles", label: "Title Suggestions" },
  { value: "improve_problem", label: "Problem Statement" },
  { value: "keywords", label: "Keywords" },
  { value: "domain_explore", label: "Domain Angles" },
  { value: "paper_discovery", label: "Paper Discovery (Live)" },
];

export default function AssistantPage() {
  const [form, setForm] = useState({ topic: "", domain: "", mode: "refine_topic", include_external: true });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await assistantApi.suggest(form);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#EEF4FB] border border-[#D4E2F3] px-2.5 py-0.5 text-[11px] font-semibold text-[#376DB2] mb-2">
          <IconBot className="h-3.5 w-3.5" />
          Research Guidance
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">AI Research Assistant</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Refine topics, generate structured FYP titles, improve problem statements, and discover real papers via Semantic Scholar and DBLP.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      <form onSubmit={handleSubmit} className="iq-card p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap gap-2">
          {MODES.map((m) => (
            <button
              key={m.value}
              type="button"
              onClick={() => setForm({ ...form, mode: m.value })}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold border transition-colors cursor-pointer ${
                form.mode === m.value
                  ? "border-[#376DB2] bg-[#EEF4FB] text-[#193452]"
                  : "border-[#E4EAF1] bg-[#F7F9FC] text-[#5B6B82] hover:text-[#193452]"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="iq-label">Research Topic or Idea *</label>
            <input required minLength={3} className="iq-input" value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} placeholder="e.g., Automated grading for Roman Urdu assignments" />
          </div>
          <div>
            <label className="iq-label">Domain</label>
            <input className="iq-input" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} placeholder="e.g., Education AI" />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <label className="flex items-center gap-2 text-xs text-[#5B6B82] cursor-pointer">
            <input
              type="checkbox"
              checked={form.include_external}
              onChange={(e) => setForm({ ...form, include_external: e.target.checked })}
            />
            Query live Semantic Scholar &amp; DBLP metadata
          </label>
          <button type="submit" disabled={loading} className="iq-btn-primary">
            <IconSparkle className="h-4 w-4" />
            {loading ? "Generating Guidance..." : "Get Research Assistance"}
          </button>
        </div>
      </form>

      {result && (
        <div className="space-y-5">
          <div className="rounded-xl border border-[#D4E2F3] bg-[#EEF4FB] px-4 py-3 text-xs text-[#193452]">
            {result.disclaimer}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Suggested Academic Titles</h2>
              <ul className="space-y-2 text-xs text-[#243247]">
                {(result.suggested_titles || []).map((t, i) => (
                  <li key={i} className="rounded-lg bg-[#F7F9FC] border border-[#E4EAF1] px-3 py-2 font-medium">{t}</li>
                ))}
              </ul>
            </section>
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Refined Problem Statement Prompt</h2>
              <p className="text-xs leading-relaxed text-[#243247] rounded-lg bg-[#F7F9FC] border border-[#E4EAF1] p-3">
                {result.refined_problem_statement}
              </p>
              <div className="pt-1">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#738196] mb-2">Recommended Keywords</div>
                <div className="flex flex-wrap gap-1.5">
                  {(result.recommended_keywords || []).map((kw) => (
                    <span key={kw} className="iq-badge bg-[#E8F5F3] text-[#19635B] border border-[#C4E7E2]">{kw}</span>
                  ))}
                </div>
              </div>
            </section>
          </div>

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Domain Exploration Angles</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {(result.domain_angles || []).map((a, i) => (
                <div key={i} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 text-xs space-y-1">
                  <div className="font-bold text-[#193452]">{a.angle}</div>
                  <p className="text-[#5B6B82]">{a.description}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="iq-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#193452]">Live Scholarly Discovery (Semantic Scholar &amp; DBLP)</h2>
            {!result.external_papers?.length ? (
              <p className="text-xs text-[#738196]">
                {result.external_status === "not_requested"
                  ? "Enable live metadata search above to discover published papers."
                  : "No live external papers returned right now (service may be offline or rate-limited). No citations were fabricated."}
              </p>
            ) : (
              <div className="space-y-2.5">
                {result.external_papers.map((paper, idx) => (
                  <div key={idx} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 text-xs space-y-1">
                    <div className="font-semibold text-[#193452]">{paper.title}</div>
                    <div className="text-[#738196]">
                      {(paper.authors || []).slice(0, 4).join(", ")} {paper.year ? `(${paper.year})` : ""} &middot; {paper.publication || paper.source}
                    </div>
                    {paper.url && (
                      <a href={paper.url} target="_blank" rel="noreferrer" className="text-[#376DB2] font-semibold hover:underline">
                        Open source record &rarr;
                      </a>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
