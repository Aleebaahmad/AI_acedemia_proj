import { useCallback, useEffect, useState } from "react";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function FacultyRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [rejectId, setRejectId] = useState(null);
  const [rejectNote, setRejectNote] = useState("");

  const load = useCallback((statusFilter = filter) => {
    setLoading(true);
    facultyApi
      .supervisionRequests(statusFilter)
      .then((rows) => {
        setRequests(rows);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [filter]);

  useEffect(() => {
    load(filter);
  }, [filter, load]);

  const handleAccept = async (req) => {
    setBusyId(req.id);
    setError("");
    setSuccess("");
    try {
      const res = await facultyApi.decideSupervisionRequest(req.id, { decision: "approve" });
      setSuccess(res.message || "Supervision request accepted.");
      load(filter);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (req) => {
    if (!rejectNote.trim()) {
      setError("Please provide a brief rejection reason for the student.");
      return;
    }
    setBusyId(req.id);
    setError("");
    setSuccess("");
    try {
      const res = await facultyApi.decideSupervisionRequest(req.id, {
        decision: "reject",
        note: rejectNote.trim(),
      });
      setSuccess(res.message || "Supervision request declined.");
      setRejectId(null);
      setRejectNote("");
      load(filter);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Supervision Requests</h1>
          <p className="mt-1 text-sm text-[#738196]">
            Review incoming FYP and research supervision requests, inspect linked proposals, and accept or decline with feedback.
          </p>
        </div>
        <select
          className="iq-input w-44"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="">All Requests</option>
          <option value="pending">Pending</option>
          <option value="approved">Accepted</option>
          <option value="rejected">Declined</option>
        </select>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading supervision requests...</div>
      ) : requests.length === 0 ? (
        <div className="iq-card p-10 text-center space-y-2">
          <div className="text-base font-bold text-[#193452]">No supervision requests found</div>
          <p className="text-xs text-[#738196]">
            When students select you from the Faculty Directory and submit a request, it will appear here.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {requests.map((req) => {
            const isPending = (req.status || "").startsWith("Pending");
            const isBusy = busyId === req.id;
            const isRejecting = rejectId === req.id;
            return (
              <article key={req.id} className="iq-card p-5 space-y-3.5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="iq-badge bg-[#EEF4FB] text-[#193452] border border-[#D4E2F3]">
                        {req.type_label}
                      </span>
                      <span className="text-xs text-[#738196]">{req.route_label}</span>
                    </div>
                    <h2 className="text-base font-bold text-[#193452]">
                      {req.student_name || "Student"}{" "}
                      <span className="text-xs font-normal text-[#738196]">({req.student_email})</span>
                    </h2>
                  </div>
                  <StatusPill status={req.status} />
                </div>

                {req.project_title && (
                  <div className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 text-xs space-y-1">
                    <div className="font-bold text-[#193452]">
                      Proposed Project: {req.project_title}
                    </div>
                    {req.project_domain && (
                      <div className="text-[#268B80] font-medium">{req.project_domain}</div>
                    )}
                    {req.project_abstract && (
                      <p className="text-[#5B6B82] leading-relaxed">{req.project_abstract}</p>
                    )}
                  </div>
                )}

                {req.message && (
                  <div className="text-xs text-[#243247] leading-relaxed">
                    <span className="font-semibold text-[#193452]">Student message:</span>{" "}
                    {req.message}
                  </div>
                )}

                {req.co_supervisor_name && (
                  <div className="text-xs text-[#738196]">
                    Requested Co-supervisor: <strong className="text-[#243247]">{req.co_supervisor_name}</strong>
                  </div>
                )}

                {req.rejection_note && (
                  <div className="rounded-lg bg-[#FEF2F2] border border-[#FECACA] px-3 py-2 text-xs text-[#991B1B]">
                    <strong>Decline reason:</strong> {req.rejection_note}
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#E4EAF1]">
                  <span className="text-[11px] text-[#9AA6B8]">
                    Submitted {new Date(req.created_at).toLocaleString()}
                  </span>
                  {isPending && (
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => handleAccept(req)}
                        className="iq-btn-accent py-1.5 px-3.5 text-xs"
                      >
                        {isBusy ? "Processing..." : "Accept Request"}
                      </button>
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => {
                          setRejectId(isRejecting ? null : req.id);
                          setRejectNote("");
                        }}
                        className="rounded-[10px] border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-1.5 text-xs font-semibold text-[#B91C1C] hover:bg-red-100 cursor-pointer"
                      >
                        Decline
                      </button>
                    </div>
                  )}
                </div>

                {isRejecting && (
                  <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2]/60 p-4 space-y-2.5">
                    <label className="iq-label text-[#991B1B]">Reason for declining *</label>
                    <textarea
                      rows={2}
                      className="iq-input"
                      value={rejectNote}
                      onChange={(e) => setRejectNote(e.target.value)}
                      placeholder="Explain briefly (e.g., capacity reached, suggest another topic or faculty member)..."
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setRejectId(null)}
                        className="iq-btn-secondary py-1.5 px-3 text-xs"
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => handleReject(req)}
                        className="rounded-[10px] bg-[#B91C1C] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#991B1B] cursor-pointer"
                      >
                        Confirm Decline
                      </button>
                    </div>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
