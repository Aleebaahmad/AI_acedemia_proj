import { useEffect, useState } from "react";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { IconShield } from "../components/Icons";
import { facultyApi } from "../services/api";

export default function ProposalReviewsPage() {
  const [proposals, setProposals] = useState([]);
  const [selected, setSelected] = useState(null);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [decisionForm, setDecisionForm] = useState({
    decision: "approved",
    reason: "",
    comments: "",
    publish_to_repository: false,
    progress_percent: 40,
  });

  const loadProposals = (statusFilter = filter) => {
    setLoading(true);
    facultyApi
      .proposals(statusFilter)
      .then((rows) => {
        setProposals(rows);
        if (rows.length > 0 && !selected) setSelected(rows[0]);
        else if (selected) {
          const match = rows.find((r) => r.id === selected.id);
          setSelected(match || rows[0] || null);
        }
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadProposals();
  }, []);

  const handleSubmitDecision = async (e) => {
    e.preventDefault();
    if (!selected) return;
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      await facultyApi.reviewProposal(selected.id, {
        ...decisionForm,
        progress_percent: Number(decisionForm.progress_percent),
      });
      setSuccess(`Recorded human review decision (${decisionForm.decision.replace(/_/g, " ")}) for “${selected.title}”.`);
      setDecisionForm({ decision: "approved", reason: "", comments: "", publish_to_repository: false, progress_percent: 40 });
      loadProposals(filter);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Proposal Review Workspace</h1>
          <p className="mt-1 text-sm text-[#738196]">
            Inspect student proposals alongside AI novelty assessments. Your final decision is stored separately as the official academic record.
          </p>
        </div>
        <select
          className="iq-input w-auto"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value);
            loadProposals(e.target.value);
          }}
        >
          <option value="">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="in_review">In Review</option>
          <option value="revision_requested">Revision Requested</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading proposal queue...</div>
      ) : proposals.length === 0 ? (
        <div className="iq-card p-10 text-center text-sm text-[#738196]">
          No student proposals match this filter within your authorized scope.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Queue */}
          <aside className="iq-card lg:col-span-4 divide-y divide-[#E4EAF1] overflow-hidden self-start">
            <div className="px-4 py-3 bg-[#F7F9FC] text-xs font-semibold uppercase tracking-wider text-[#738196]">
              Proposals ({proposals.length})
            </div>
            {proposals.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setSelected(p)}
                className={`w-full text-left p-4 space-y-1.5 transition-colors cursor-pointer ${
                  selected?.id === p.id ? "bg-[#EEF4FB]" : "hover:bg-[#F7F9FC]"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-bold text-[#193452] leading-snug">{p.title}</span>
                </div>
                <div className="text-[11px] text-[#738196]">
                  {p.owner_name || "Student"} &middot; {p.domain}
                </div>
                <div className="flex items-center justify-between gap-2 pt-0.5">
                  <StatusPill status={p.review_status || p.status} />
                  <span className="text-[11px] font-semibold text-[#19635B]">
                    Novelty: {p.novelty_score ?? "—"}%
                  </span>
                </div>
              </button>
            ))}
          </aside>

          {/* Review Workspace */}
          {selected && (
            <div className="lg:col-span-8 space-y-5">
              <section className="iq-card p-5 sm:p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E4EAF1] pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-[#193452]">{selected.title}</h2>
                    <p className="text-xs text-[#738196] mt-0.5">
                      Submitted by {selected.owner_name || "Student"} &middot; {selected.domain} &middot; v{selected.version || 1}
                    </p>
                  </div>
                  <StatusPill status={selected.review_status || selected.status} />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] p-3.5 space-y-1">
                    <div className="font-semibold text-[#193452]">Abstract</div>
                    <p className="text-[#5B6B82] leading-relaxed">{selected.abstract}</p>
                  </div>
                  <div className="rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] p-3.5 space-y-1">
                    <div className="font-semibold text-[#193452]">Problem Statement</div>
                    <p className="text-[#5B6B82] leading-relaxed">{selected.problem_statement}</p>
                  </div>
                </div>
              </section>

              {/* Human Decision Form */}
              <form onSubmit={handleSubmitDecision} className="iq-card p-5 sm:p-6 space-y-4 border-[#D4E2F3]">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-base font-bold text-[#193452]">Record Faculty Decision</h3>
                    <p className="text-xs text-[#738196]">
                      Human-in-the-loop governance: AI assists with analysis, faculty decides.
                    </p>
                  </div>
                  <IconShield className="h-5 w-5 text-[#268B80] shrink-0" />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="iq-label">Decision *</label>
                    <select
                      className="iq-input"
                      value={decisionForm.decision}
                      onChange={(e) => setDecisionForm({ ...decisionForm, decision: e.target.value })}
                    >
                      <option value="approved">Approve Proposal</option>
                      <option value="revision_requested">Request Revisions</option>
                      <option value="rejected">Reject with Justification</option>
                      <option value="commented">Add Comment Only</option>
                    </select>
                  </div>
                  <div>
                    <label className="iq-label">Updated Progress (%)</label>
                    <input
                      type="number"
                      min={0}
                      max={100}
                      className="iq-input"
                      value={decisionForm.progress_percent}
                      onChange={(e) => setDecisionForm({ ...decisionForm, progress_percent: e.target.value })}
                    />
                  </div>
                </div>

                <div>
                  <label className="iq-label">Justification / Reason *</label>
                  <textarea
                    required
                    minLength={5}
                    rows={2}
                    className="iq-input"
                    value={decisionForm.reason}
                    onChange={(e) => setDecisionForm({ ...decisionForm, reason: e.target.value })}
                    placeholder="Provide academic justification for approval, revisions, or rejection..."
                  />
                </div>

                <div>
                  <label className="iq-label">Additional Comments for Student (Optional)</label>
                  <textarea
                    rows={2}
                    className="iq-input"
                    value={decisionForm.comments}
                    onChange={(e) => setDecisionForm({ ...decisionForm, comments: e.target.value })}
                  />
                </div>

                {decisionForm.decision === "approved" && (
                  <label className="flex items-center gap-2 text-xs text-[#243247] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={decisionForm.publish_to_repository}
                      onChange={(e) => setDecisionForm({ ...decisionForm, publish_to_repository: e.target.checked })}
                    />
                    Publish approved project to searchable Departmental Repository
                  </label>
                )}

                <div className="flex justify-end pt-2 border-t border-[#E4EAF1]">
                  <button type="submit" disabled={submitting} className="iq-btn-primary">
                    {submitting ? "Recording Decision..." : "Save Faculty Decision"}
                  </button>
                </div>
              </form>

              {selected.analysis_summary && <AnalysisResultsPanel analysis={selected.analysis_summary} />}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
