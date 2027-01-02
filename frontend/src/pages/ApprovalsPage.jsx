import { useCallback, useEffect, useMemo, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { isFacultyUser } from "../components/ProtectedRoute";
import { approvalsApi, invoicesApi, supervisorRequestsApi } from "../services/api";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function roleLabel(type) {
  return INSTRUCTOR_TYPE_LABELS[type] || type || "";
}

const TYPE_TONES = {
  invoice: "bg-[#EEF4FB] text-[#193452] border-[#D4E2F3]",
  fyp_supervisor: "bg-[#E8F5F3] text-[#19635B] border-[#C4E7E2]",
  research_supervisor: "bg-[#F1F5FA] text-[#376DB2] border-[#CBD7E6]",
};

function statusTone(status) {
  if (status === "Approved") return "bg-[#ECFDF5] text-[#166534] border-[#C6EBD9]";
  if (status === "Rejected") return "bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]";
  if (status === "Pending at Instructor") return "bg-[#EEF4FB] text-[#2C5A96] border-[#D4E2F3]";
  return "bg-[#FFFBEB] text-[#92400E] border-[#FDE68A]";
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

function timeValue(value) {
  if (!value) return 0;
  const normalized =
    value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`;
  const time = new Date(normalized).getTime();
  return Number.isNaN(time) ? 0 : time;
}

export default function ApprovalsPage() {
  const { user } = useAuth();
  const role = (user?.role || "").trim().toLowerCase();
  const isHod = role === "hod";
  const isInstructor = role === "instructor";
  const allowed = isFacultyUser(user);

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(allowed);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busyKey, setBusyKey] = useState(null);
  const [rejectKey, setRejectKey] = useState(null);
  const [rejectNote, setRejectNote] = useState("");
  const [filter, setFilter] = useState("all");
  const [urgentAction, setUrgentAction] = useState(null); // { key, mode }
  const [urgentReason, setUrgentReason] = useState("");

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

  // Urgent first, then newest first.
  const sortedItems = useMemo(
    () =>
      [...items].sort(
        (a, b) =>
          (b.is_urgent ? 1 : 0) - (a.is_urgent ? 1 : 0) ||
          timeValue(b.created_at) - timeValue(a.created_at)
      ),
    [items]
  );
  const urgentItems = sortedItems.filter((item) => item.is_urgent);
  const visibleItems = filter === "urgent" ? urgentItems : sortedItems;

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

  const openUrgentForm = (item, mode) => {
    const key = itemKey(item);
    setError("");
    setSuccess("");
    if (urgentAction && urgentAction.key === key && urgentAction.mode === mode) {
      setUrgentAction(null);
      setUrgentReason("");
      return;
    }
    setUrgentAction({ key, mode });
    setUrgentReason(item.urgency_reason || "");
  };

  const handleUrgentSubmit = async (item) => {
    setError("");
    setSuccess("");
    const mode = urgentAction?.mode;
    if (!urgentReason.trim()) {
      setError("Please give a reason for the urgent request.");
      return;
    }
    setBusyKey(itemKey(item));
    try {
      const res =
        mode === "to-instructor"
          ? await approvalsApi.urgentToInstructor(item.id, urgentReason.trim())
          : await approvalsApi.markUrgent(item.id, urgentReason.trim());
      setSuccess(res.message);
      setUrgentAction(null);
      setUrgentReason("");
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
      const blob =
        item.request_type === "invoice"
          ? await invoicesApi.downloadFile(item.id)
          : await supervisorRequestsApi.downloadFile(item.id);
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
        <h1 className="text-2xl font-bold text-[#193452]">
          {isHod ? "HOD Approval Requests" : isInstructor ? "Instructor Approval Requests" : "Approval Requests"}
        </h1>
        <p className="mt-1 text-sm text-[#738196]">
          {isHod
            ? "Requests addressed to you as HOD and waiting for your approval: Student Invoice, FYP supervisor, and Research supervisor requests."
            : isInstructor
            ? "Requests assigned to you as the instructor or supervisor and waiting for your approval: Student Invoice, FYP supervisor, and Research supervisor requests."
            : "This page is for HOD and instructor accounts."}
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-4 text-sm text-[#991B1B]">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-xl border border-[#C6EBD9] bg-[#ECFDF5] p-4 text-sm text-[#166534]">
          {success}
        </div>
      )}

      {!allowed ? (
        <div className="rounded-xl border border-[#E4EAF1] bg-white p-5 text-sm text-[#738196]">
          Sign in with an HOD or instructor account to manage approval requests.
        </div>
      ) : (
        <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-[#193452]">Waiting for me</h2>
            <div className="inline-flex rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] p-0.5">
              {[
                { value: "all", label: `All (${sortedItems.length})` },
                { value: "urgent", label: `Urgent (${urgentItems.length})` },
              ].map((tab) => (
                <button
                  key={tab.value}
                  type="button"
                  onClick={() => setFilter(tab.value)}
                  className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors ${
                    filter === tab.value
                      ? tab.value === "urgent"
                        ? "bg-[#B91C1C] text-white"
                        : "bg-[#193452] text-white"
                      : "text-[#5B6B82] hover:text-[#193452]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>
          {loading ? (
            <p className="mt-4 text-sm text-[#738196]">Loading requests...</p>
          ) : visibleItems.length === 0 ? (
            <div className="mt-4 rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
              {filter === "urgent"
                ? "No urgent requests are waiting for you."
                : "No requests are waiting for you."}
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              {visibleItems.map((item) => {
                const key = itemKey(item);
                const isBusy = busyKey === key;
                const isRejectOpen = rejectKey === key;
                const awaitingInstructor = Boolean(item.awaiting_instructor);
                const canUrgentMark =
                  isHod &&
                  item.request_type === "invoice" &&
                  !awaitingInstructor &&
                  item.status === "Pending at HOD" &&
                  !item.is_urgent;
                const canUrgentToInstructor =
                  isHod &&
                  item.request_type === "invoice" &&
                  awaitingInstructor &&
                  item.status === "Pending at Instructor";
                const approveLabel =
                  isHod && item.route === "hod_then_instructor"
                    ? "Approve and send to instructor"
                    : "Approve request";
                const instructorLabel =
                  item.request_type === "invoice" ? "Instructor" : "Supervisor";
                const urgentOpenHere = urgentAction?.key === key;
                const isUrgentFormOpen =
                  urgentOpenHere &&
                  ((urgentAction.mode === "mark" && canUrgentMark) ||
                    (urgentAction.mode === "to-instructor" && canUrgentToInstructor));
                return (
                  <div key={key} className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`inline-block rounded border px-2 py-0.5 text-[11px] font-medium ${
                              TYPE_TONES[item.request_type] ||
                              "bg-[#F1F5FA] text-[#243247] border-[#CBD7E6]"
                            }`}
                          >
                            {item.type_label}
                          </span>
                          {item.is_urgent && (
                            <span className="inline-block rounded bg-[#B91C1C] px-2 py-0.5 text-[10px] font-bold tracking-wide text-white">
                              URGENT
                            </span>
                          )}
                          <span className="text-xs text-[#738196]">
                            Route: {item.route_label}
                          </span>
                        </div>
                        {item.file_name && (
                          <div className="font-medium text-[#193452] break-all">{item.file_name}</div>
                        )}
                        {item.is_urgent && (
                          <div className="rounded-md border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]">
                            Urgent reason: {item.urgency_reason || "—"}
                          </div>
                        )}
                        {item.approver_role && (
                          <div className="text-xs font-semibold text-[#2C5A96]">
                            Your role: {item.approver_role}
                          </div>
                        )}
                        <div className="text-xs text-[#738196]">
                          Student: {item.student_name || "—"}
                          {item.student_email ? ` (${item.student_email})` : ""}
                        </div>
                        {item.hod_name && (
                          <div className="text-xs text-[#738196]">HOD: {item.hod_name}</div>
                        )}
                        {item.instructor_name && (
                          <div className="text-xs text-[#738196]">
                            {instructorLabel}: {item.instructor_name}
                            {item.instructor_type ? ` (${roleLabel(item.instructor_type)})` : ""}
                          </div>
                        )}
                        {item.co_supervisor_name && (
                          <div className="text-xs text-[#738196]">
                            Co-supervisor: {item.co_supervisor_name}
                            {item.co_supervisor_type
                              ? ` (${roleLabel(item.co_supervisor_type)})`
                              : ""}
                          </div>
                        )}
                      </div>
                      <div className="flex shrink-0 flex-col items-end gap-1">
                        <span
                          className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                            item.status
                          )}`}
                        >
                          {item.status}
                        </span>
                        {awaitingInstructor && (
                          <span className="text-[11px] text-[#738196]">
                            Approved by you. Waiting for instructor.
                          </span>
                        )}
                      </div>
                    </div>

                    {item.rejection_note && (
                      <div className="mt-2 text-xs text-[#991B1B]">
                        Rejection note: {item.rejection_note}
                      </div>
                    )}

                    <div className="mt-2 text-xs text-[#738196]">
                      Submitted: {formatDate(item.created_at)}
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2">
                      {!awaitingInstructor && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleApprove(item)}
                            disabled={isBusy}
                            className="rounded-lg bg-[#268B80] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#1F766D] disabled:opacity-60 transition-colors"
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
                            className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs font-semibold text-[#991B1B] hover:bg-[#991B1B]/20 disabled:opacity-60 transition-colors"
                          >
                            {isRejectOpen ? "Cancel Reject" : "Reject"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleResend(item)}
                            disabled={isBusy}
                            className="rounded-lg border border-[#CBD7E6] bg-white px-3 py-1.5 text-xs font-semibold text-[#243247] hover:bg-[#F1F5FA] disabled:opacity-60 transition-colors"
                          >
                            Resend email
                          </button>
                        </>
                      )}
                      {canUrgentMark && (
                        <button
                          type="button"
                          onClick={() => openUrgentForm(item, "mark")}
                          disabled={isBusy}
                          className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs font-semibold text-[#991B1B] hover:bg-[#991B1B]/20 disabled:opacity-60 transition-colors"
                        >
                          {isUrgentFormOpen ? "Cancel Urgent" : "Mark urgent"}
                        </button>
                      )}
                      {canUrgentToInstructor && (
                        <button
                          type="button"
                          onClick={() => openUrgentForm(item, "to-instructor")}
                          disabled={isBusy || item.is_urgent}
                          title={
                            item.is_urgent
                              ? "This application is already urgent for the instructor."
                              : "Send a new URGENT email to the instructor"
                          }
                          className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-3 py-1.5 text-xs font-semibold text-[#991B1B] hover:bg-[#991B1B]/20 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                        >
                          {isUrgentFormOpen ? "Cancel Urgent" : "Send urgent to instructor"}
                        </button>
                      )}
                      {item.file_name && (
                        <button
                          type="button"
                          onClick={() => handleDownload(item)}
                          disabled={isBusy}
                          className="rounded-lg border border-blue-500/40 bg-blue-500/10 px-3 py-1.5 text-xs font-semibold text-[#2C5A96] hover:bg-[#2C5A96]/20 disabled:opacity-60 transition-colors"
                        >
                          Download file
                        </button>
                      )}
                    </div>

                    {isUrgentFormOpen && (
                      <div className="mt-3 space-y-2 rounded-lg border border-[#FECACA] bg-white p-3">
                        <label
                          htmlFor={`urgent-reason-${key}`}
                          className="block text-xs font-semibold text-[#991B1B]"
                        >
                          Urgency reason (required)
                        </label>
                        <textarea
                          id={`urgent-reason-${key}`}
                          rows={2}
                          maxLength={200}
                          value={urgentReason}
                          onChange={(event) => setUrgentReason(event.target.value)}
                          placeholder="Short reason why this application is urgent"
                          className="block w-full rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-sm text-[#243247] placeholder:text-[#991B1B]/60"
                        />
                        <div className="flex items-center justify-between gap-3">
                          <span className="text-xs text-[#738196]">
                            {urgentReason.length}/200 characters
                          </span>
                          <button
                            type="button"
                            onClick={() => handleUrgentSubmit(item)}
                            disabled={isBusy}
                            className="rounded-lg bg-[#B91C1C] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#991B1B] disabled:opacity-60 transition-colors"
                          >
                            {isBusy
                              ? "Please wait..."
                              : urgentAction.mode === "to-instructor"
                              ? "Send urgent email"
                              : "Confirm Urgent"}
                          </button>
                        </div>
                      </div>
                    )}

                    {isRejectOpen && (
                      <div className="mt-3 space-y-2 rounded-lg border border-[#E4EAF1] bg-white p-3">
                        <label
                          htmlFor={`reject-note-${key}`}
                          className="block text-xs font-semibold text-[#243247]"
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
                          className="block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                        />
                        <button
                          type="button"
                          onClick={() => handleReject(item)}
                          disabled={isBusy}
                          className="rounded-lg bg-[#B91C1C] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#991B1B] disabled:opacity-60 transition-colors"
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
