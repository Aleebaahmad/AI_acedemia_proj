import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { invoicesApi } from "../services/api";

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

export default function ApprovalsPage() {
  const { user } = useAuth();
  const role = (user?.role || "").trim().toLowerCase();
  const isHod = role === "hod";
  const isInstructor = role === "instructor";
  const allowed = isHod || isInstructor;
  const pendingStatus = isHod ? "Pending at HOD" : "Pending at Instructor";

  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(allowed);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [rejectId, setRejectId] = useState(null);
  const [rejectNote, setRejectNote] = useState("");

  const load = useCallback(() => {
    if (!allowed) return;
    setLoading(true);
    invoicesApi
      .pending()
      .then((data) => {
        setApplications(data);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [allowed]);

  useEffect(() => {
    load();
  }, [load]);

  const handleApprove = async (app) => {
    setError("");
    setSuccess("");
    setBusyId(app.id);
    try {
      const res = await invoicesApi.approveById(app.id);
      setSuccess(res.message);
      setRejectId(null);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (app) => {
    setError("");
    setSuccess("");
    if (!rejectNote.trim()) {
      setError("Please write a short rejection note.");
      return;
    }
    setBusyId(app.id);
    try {
      const res = await invoicesApi.rejectById(app.id, rejectNote.trim());
      setSuccess(res.message);
      setRejectId(null);
      setRejectNote("");
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleResend = async (app) => {
    setError("");
    setSuccess("");
    setBusyId(app.id);
    try {
      const res = await invoicesApi.resend(app.id);
      setSuccess(res.message);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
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
            ? "Applications addressed to you as HOD. Approve to email the instructor, or reject with a note."
            : isInstructor
            ? "Applications assigned to you as the instructor. Approve or reject with a note."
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
          <h2 className="text-base font-semibold text-white">Requests</h2>
          {loading ? (
            <p className="mt-4 text-sm text-slate-400">Loading requests...</p>
          ) : applications.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
              No applications for your account yet.
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              {applications.map((app) => {
                const canAct = app.status === pendingStatus;
                const isBusy = busyId === app.id;
                return (
                  <div
                    key={app.id}
                    className="rounded-lg border border-slate-800 bg-slate-950 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="font-medium text-slate-100 break-all">{app.file_name}</div>
                        <div className="mt-1 text-xs text-slate-400">
                          Student: {app.student_name || "—"}
                          {app.student_email ? ` (${app.student_email})` : ""}
                        </div>
                        <div className="mt-0.5 text-xs text-slate-400">
                          {app.recipient_role === "hod" ? "HOD" : "Instructor"}: {app.recipient_name}
                          {app.teacher_name && app.recipient_role === "hod"
                            ? ` · Instructor: ${app.teacher_name}`
                            : ""}
                        </div>
                        {app.note && (
                          <div className="mt-1 text-xs text-slate-400">Student note: {app.note}</div>
                        )}
                      </div>
                      <span
                        className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                          app.status
                        )}`}
                      >
                        {app.status}
                      </span>
                    </div>

                    {app.status === "Rejected" && app.rejection_note && (
                      <div className="mt-2 text-xs text-rose-300">
                        Rejection note: {app.rejection_note}
                      </div>
                    )}

                    <div className="mt-2 text-xs text-slate-500">
                      Submitted: {formatDate(app.created_at)}
                    </div>

                    {canAct && (
                      <>
                        <div className="mt-3 flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => handleApprove(app)}
                            disabled={isBusy}
                            className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-60 transition-colors"
                          >
                            {isBusy
                              ? "Please wait..."
                              : isHod
                              ? "Approve and send to instructor"
                              : "Approve application"}
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setRejectId((prev) => (prev === app.id ? null : app.id));
                              setRejectNote("");
                              setError("");
                            }}
                            disabled={isBusy}
                            className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-60 transition-colors"
                          >
                            {rejectId === app.id ? "Cancel Reject" : "Reject"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleResend(app)}
                            disabled={isBusy}
                            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-800 disabled:opacity-60 transition-colors"
                          >
                            Resend email
                          </button>
                        </div>

                        {rejectId === app.id && (
                          <div className="mt-3 space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-3">
                            <label
                              htmlFor={`reject-note-${app.id}`}
                              className="block text-xs font-semibold text-slate-300"
                            >
                              Rejection note (required)
                            </label>
                            <textarea
                              id={`reject-note-${app.id}`}
                              rows={2}
                              maxLength={500}
                              value={rejectNote}
                              onChange={(event) => setRejectNote(event.target.value)}
                              placeholder="Write a short reason for the rejection"
                              className="block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500"
                            />
                            <button
                              type="button"
                              onClick={() => handleReject(app)}
                              disabled={isBusy}
                              className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-500 disabled:opacity-60 transition-colors"
                            >
                              {isBusy ? "Please wait..." : "Confirm Reject"}
                            </button>
                          </div>
                        )}
                      </>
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
