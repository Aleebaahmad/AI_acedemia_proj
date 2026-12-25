import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { approvalsApi, invoicesApi } from "../services/api";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function roleLabel(type) {
  return INSTRUCTOR_TYPE_LABELS[type] || type || "";
}

const TYPE_TONES = {
  invoice: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  fyp_supervisor: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  research_supervisor: "bg-violet-500/15 text-violet-300 border-violet-500/30",
};

function statusTone(status) {
  if (status === "Approved") return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  if (status === "Rejected") return "bg-rose-500/15 text-rose-300 border-rose-500/30";
  if (status === "Pending at Instructor") return "bg-blue-500/15 text-blue-300 border-blue-500/30";
  return "bg-amber-500/15 text-amber-300 border-amber-500/30";
}

function formatDate(value) {
  if (!value) return "—";
  const normalized =
    value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function itemKey(item) {
  return `${item.request_type}:${item.id}`;
}

export default function ApprovalsPage() {
  const { user } = useAuth();
  const role = (user?.role || "").trim().toLowerCase();
  const isHod = role === "hod";
  const isInstructor = role === "instructor";
  const allowed = isHod || isInstructor;

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(allowed);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busyKey, setBusyKey] = useState(null);
  const [rejectKey, setRejectKey] = useState(null);
  const [rejectNote, setRejectNote] = useState("");

  const load = useCallback(() => {
    if (!allowed) return;
    setLoading(true);
    approvalsApi
      .pending()
      .then((data) => {
        setItems(data);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [allowed]);

  useEffect(() => {
    load();
  }, [load]);

  const handleApprove = async (item) => {
    setError("");
    setSuccess("");
    setBusyKey(itemKey(item));
    try {
      const res = await approvalsApi.approve(item.request_type, item.id);
      setSuccess(res.message);
      setRejectKey(null);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyKey(null);
    }
  };

  const handleReject = async (item) => {
    setError("");
    setSuccess("");
    if (!rejectNote.trim()) {
      setError("Please write a short rejection note.");
      return;
    }
    setBusyKey(itemKey(item));
    try {
      const res = await approvalsApi.reject(item.request_type, item.id, rejectNote.trim());
      setSuccess(res.message);
      setRejectKey(null);
      setRejectNote("");
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyKey(null);
    }
  };

  const handleResend = async (item) => {
    setError("");
    setSuccess("");
    setBusyKey(itemKey(item));
    try {
      const res = await approvalsApi.resend(item.request_type, item.id);
      setSuccess(res.message);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyKey(null);
    }
  };

  const handleDownload = async (item) => {
    setError("");
    try {
      const blob = await invoicesApi.downloadFile(item.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = item.file_name || "application";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">
          {isHod ? "HOD Approval Requests" : isInstructor ? "Instructor Approval Requests" : "Approval Requests"}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          {isHod
            ? "Requests addressed to you as HOD and waiting for your approval: Student Invoice, FYP supervisor, and Research supervisor requests."
            : isInstructor
            ? "Requests assigned to you as the instructor or supervisor and waiting for your approval: Student Invoice, FYP supervisor, and Research supervisor requests."
            : "This page is for HOD and instructor accounts."}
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

      {!allowed ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 text-sm text-slate-400">
          Sign in with an HOD or instructor account to manage approval requests.
        </div>
      ) : (
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="text-base font-semibold text-white">Waiting for me</h2>
          {loading ? (
            <p className="mt-4 text-sm text-slate-400">Loading requests...</p>
          ) : items.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
              No requests are waiting for you.
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              {items.map((item) => {
                const key = itemKey(item);
                const isBusy = busyKey === key;
                const isRejectOpen = rejectKey === key;
                const approveLabel =
                  isHod && item.route === "hod_then_instructor"
                    ? "Approve and send to instructor"
                    : "Approve request";
                const instructorLabel =
                  item.request_type === "invoice" ? "Instructor" : "Supervisor";
                return (
                  <div key={key} className="rounded-lg border border-slate-800 bg-slate-950 p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`inline-block rounded border px-2 py-0.5 text-[11px] font-medium ${
                              TYPE_TONES[item.request_type] ||
                              "bg-slate-800 text-slate-300 border-slate-700"
                            }`}
                          >
                            {item.type_label}
                          </span>
                          <span className="text-xs text-slate-400">
                            Route: {item.route_label}
                          </span>
                        </div>
                        {item.file_name && (
                          <div className="font-medium text-slate-100 break-all">{item.file_name}</div>
                        )}
                        <div className="text-xs text-slate-400">
                          Student: {item.student_name || "—"}
                          {item.student_email ? ` (${item.student_email})` : ""}
                        </div>
                        {item.hod_name && (
                          <div className="text-xs text-slate-400">HOD: {item.hod_name}</div>
                        )}
                        {item.instructor_name && (
                          <div className="text-xs text-slate-400">
                            {instructorLabel}: {item.instructor_name}
                            {item.instructor_type ? ` (${roleLabel(item.instructor_type)})` : ""}
                          </div>
                        )}
                        {item.co_supervisor_name && (
                          <div className="text-xs text-slate-400">
                            Co-supervisor: {item.co_supervisor_name}
                            {item.co_supervisor_type
                              ? ` (${roleLabel(item.co_supervisor_type)})`
                              : ""}
                          </div>
                        )}
                        <div className="text-xs text-slate-300">
                          Student message: {item.message || "—"}
                        </div>
                      </div>
                      <span
                        className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                          item.status
                        )}`}
                      >
                        {item.status}
                      </span>
                    </div>

                    {item.rejection_note && (
                      <div className="mt-2 text-xs text-rose-300">
                        Rejection note: {item.rejection_note}
                      </div>
                    )}

                    <div className="mt-2 text-xs text-slate-500">
                      Submitted: {formatDate(item.created_at)}
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => handleApprove(item)}
                        disabled={isBusy}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-60 transition-colors"
                      >
                        {isBusy ? "Please wait..." : approveLabel}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setRejectKey((prev) => (prev === key ? null : key));
                          setRejectNote("");
                          setError("");
                        }}
                        disabled={isBusy}
                        className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-60 transition-colors"
                      >
                        {isRejectOpen ? "Cancel Reject" : "Reject"}
                      </button>
                      <button
                        type="button"
                        onClick={() => handleResend(item)}
                        disabled={isBusy}
                        className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-800 disabled:opacity-60 transition-colors"
                      >
                        Resend email
                      </button>
                      {item.file_name && (
                        <button
                          type="button"
                          onClick={() => handleDownload(item)}
                          disabled={isBusy}
                          className="rounded-lg border border-blue-500/40 bg-blue-500/10 px-3 py-1.5 text-xs font-semibold text-blue-300 hover:bg-blue-500/20 disabled:opacity-60 transition-colors"
                        >
                          Download file
                        </button>
                      )}
                    </div>

                    {isRejectOpen && (
                      <div className="mt-3 space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-3">
                        <label
                          htmlFor={`reject-note-${key}`}
                          className="block text-xs font-semibold text-slate-300"
                        >
                          Rejection note (required)
                        </label>
                        <textarea
                          id={`reject-note-${key}`}
                          rows={2}
                          maxLength={500}
                          value={rejectNote}
                          onChange={(event) => setRejectNote(event.target.value)}
                          placeholder="Write a short reason for the rejection"
                          className="block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500"
                        />
                        <button
                          type="button"
                          onClick={() => handleReject(item)}
                          disabled={isBusy}
                          className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-500 disabled:opacity-60 transition-colors"
                        >
                          {isBusy ? "Please wait..." : "Confirm Reject"}
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
