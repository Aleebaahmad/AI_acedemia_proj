import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { invoicesApi } from "../services/api";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function roleLabel(type) {
  return INSTRUCTOR_TYPE_LABELS[type] || type || "";
}

export default function InvoiceActionPage() {
  const { token } = useParams();
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");
  const [note, setNote] = useState("");
  const [showReject, setShowReject] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    invoicesApi
      .actionInfo(token)
      .then((data) => setInfo(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  const handleApprove = async () => {
    setError("");
    setBusy(true);
    try {
      const res = await invoicesApi.approve(token);
      setResult(res.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleReject = async () => {
    setError("");
    if (!note.trim()) {
      setError("Please write a short rejection note.");
      return;
    }
    setBusy(true);
    try {
      const res = await invoicesApi.reject(token, note.trim());
      setResult(res.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const item = info?.item;
  const application = info?.application;
  const typeLabel = item?.type_label || "Student Invoice";
  const routeLabel = item?.route_label || application?.route_label || "";
  const studentLine = item?.student_name
    ? `${item.student_name}${item.student_email ? ` (${item.student_email})` : ""}`
    : application?.student_name
    ? `${application.student_name}${application.student_email ? ` (${application.student_email})` : ""}`
    : "—";
  const fileName = item?.file_name || application?.file_name || "";
  const messageText = item?.message ?? application?.note ?? "";
  const instructorLabel = (item?.request_type || "invoice") === "invoice" ? "Instructor" : "Supervisor";
  const approveLabel =
    info?.step === "hod" && item?.route === "hod_then_instructor"
      ? "Approve and send to instructor"
      : "Approve request";

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#193452] px-4 py-10">
      <div className="mx-auto w-full max-w-xl">
        <Link to="/" className="text-2xl font-bold text-[#376DB2]">
          AcademiaIQ
        </Link>
        <p className="mt-1 text-xs text-[#738196]">Approval request</p>

        <div className="mt-6 rounded-xl border border-[#E4EAF1] bg-white p-5 sm:p-6">
          {result ? (
            <div>
              <h1 className="text-lg font-semibold text-[#166534]">Action saved</h1>
              <p className="mt-2 text-sm text-[#243247]">{result}</p>
            </div>
          ) : loading ? (
            <p className="text-sm text-[#738196]">Checking the link...</p>
          ) : !info ? (
            <p className="text-sm text-[#991B1B]">{error || "Could not load this link."}</p>
          ) : !info.valid ? (
            <div>
              <h1 className="text-lg font-semibold text-[#92400E]">This link cannot be used</h1>
              <p className="mt-2 text-sm text-[#243247]">{info.message}</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <h1 className="text-lg font-semibold text-[#193452]">
                  {typeLabel} · {info.step === "hod" ? "HOD approval" : `${instructorLabel} approval`}
                </h1>
                <p className="mt-1 text-sm text-[#738196]">{info.message}</p>
              </div>

              <div className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4 text-sm">
                <div className="flex justify-between gap-3 py-1">
                  <span className="text-[#738196]">Request type</span>
                  <span className="text-right font-medium text-[#193452]">{typeLabel}</span>
                </div>
                {routeLabel && (
                  <div className="flex justify-between gap-3 py-1">
                    <span className="text-[#738196]">Route</span>
                    <span className="text-right text-[#243247]">{routeLabel}</span>
                  </div>
                )}
                <div className="flex justify-between gap-3 py-1">
                  <span className="text-[#738196]">Student</span>
                  <span className="text-right text-[#243247]">{studentLine}</span>
                </div>
                {item?.hod_name && (
                  <div className="flex justify-between gap-3 py-1">
                    <span className="text-[#738196]">HOD</span>
                    <span className="text-right text-[#243247]">{item.hod_name}</span>
                  </div>
                )}
                {item?.instructor_name && (
                  <div className="flex justify-between gap-3 py-1">
                    <span className="text-[#738196]">{instructorLabel}</span>
                    <span className="text-right text-[#243247]">
                      {item.instructor_name}
                      {item.instructor_type ? ` (${roleLabel(item.instructor_type)})` : ""}
                    </span>
                  </div>
                )}
                {item?.co_supervisor_name && (
                  <div className="flex justify-between gap-3 py-1">
                    <span className="text-[#738196]">Co-supervisor</span>
                    <span className="text-right text-[#243247]">
                      {item.co_supervisor_name}
                      {item.co_supervisor_type
                        ? ` (${roleLabel(item.co_supervisor_type)})`
                        : ""}
                    </span>
                  </div>
                )}
                {fileName && (
                  <div className="flex justify-between gap-3 py-1">
                    <span className="text-[#738196]">File</span>
                    <span className="text-right font-medium text-[#193452] break-all">
                      {fileName}
                    </span>
                  </div>
                )}
                <div className="flex justify-between gap-3 py-1">
                  <span className="text-[#738196]">Status</span>
                  <span className="text-right text-[#243247]">
                    {item?.status || application?.status}
                  </span>
                </div>
                {messageText && (
                  <div className="mt-2 border-t border-[#E4EAF1] pt-2 text-[#243247]">
                    Student message: {messageText}
                  </div>
                )}
              </div>

              {error && (
                <div className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]">
                  {error}
                </div>
              )}

              <div className="flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={handleApprove}
                  disabled={busy}
                  className="rounded-lg bg-[#268B80] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1F766D] disabled:opacity-60 transition-colors"
                >
                  {busy ? "Please wait..." : approveLabel}
                </button>
                <button
                  type="button"
                  onClick={() => setShowReject((prev) => !prev)}
                  disabled={busy}
                  className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-4 py-2 text-sm font-semibold text-[#991B1B] hover:bg-[#991B1B]/20 disabled:opacity-60 transition-colors"
                >
                  {showReject ? "Cancel Reject" : "Reject request"}
                </button>
              </div>

              {showReject && (
                <div className="space-y-3 rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
                  <label htmlFor="reject-note" className="block text-xs font-semibold text-[#243247]">
                    Rejection note (required)
                  </label>
                  <textarea
                    id="reject-note"
                    rows={3}
                    maxLength={500}
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    placeholder="Write a short reason for the rejection"
                    className="block w-full rounded-lg border border-[#CBD7E6] bg-white px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                  />
                  <button
                    type="button"
                    onClick={handleReject}
                    disabled={busy}
                    className="rounded-lg bg-[#B91C1C] px-4 py-2 text-sm font-semibold text-white hover:bg-[#991B1B] disabled:opacity-60 transition-colors"
                  >
                    {busy ? "Please wait..." : "Confirm Reject"}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
