import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { invoicesApi } from "../services/api";

const ROUTES = [
  {
    value: "hod_then_instructor",
    label: "HOD then Instructor",
    help: "The document must include the full name of the HOD and the full name of the instructor. Email goes to the HOD first, then to the instructor.",
  },
  {
    value: "hod_only",
    label: "HOD only",
    help: "The document must include the full name of the HOD only. Email goes to the HOD. HOD approval finishes the request. No instructor email.",
  },
  {
    value: "instructor_only",
    label: "Instructor only",
    help: "The document must include the full name of the instructor only. Email goes straight to that instructor.",
  },
];

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function routeHelp(route) {
  return ROUTES.find((item) => item.value === route)?.help || "";
}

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

function StatusBadge({ status }) {
  return (
    <span
      className={`inline-block whitespace-nowrap rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
        status
      )}`}
    >
      {status}
    </span>
  );
}

export default function InvoicesPage() {
  const { user } = useAuth();
  const role = (user?.role || "student").trim().toLowerCase();
  const isStudent = role === "student" || role === "researcher";

  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(isStudent);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [file, setFile] = useState(null);
  const [route, setRoute] = useState("hod_then_instructor");
  const [note, setNote] = useState("");
  const [isUrgent, setIsUrgent] = useState(false);
  const [urgencyReason, setUrgencyReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formKey, setFormKey] = useState(0);

  const loadApplications = useCallback(() => {
    if (!isStudent) return;
    setLoading(true);
    invoicesApi
      .list()
      .then((data) => {
        setApplications(data);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [isStudent]);

  useEffect(() => {
    loadApplications();
  }, [loadApplications]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!file) {
      setError("Choose a .docx or .pdf file first.");
      return;
    }
    if (isUrgent && !urgencyReason.trim()) {
      setError("Please give a reason for the urgent request.");
      return;
    }
    setSubmitting(true);
    try {
      await invoicesApi.submit(file, route, note.trim(), isUrgent, urgencyReason.trim());
      if (route === "instructor_only") {
        setSuccess(
          "Application submitted. The approval email was sent to the instructor. Status: Pending at Instructor."
        );
      } else {
        setSuccess(
          route === "hod_only"
            ? "Application submitted. The approval email was sent to the HOD. Status: Pending at HOD. HOD approval finishes the request."
            : "Application submitted. The approval email was sent to the HOD. Status: Pending at HOD."
        );
      }
      setFile(null);
      setNote("");
      setIsUrgent(false);
      setUrgencyReason("");
      setFormOpen(false);
      setFormKey((prev) => prev + 1);
      loadApplications();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#193452]">Student Invoice</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Submit an invoice application and track its email approval status.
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

      {!isStudent ? (
        <div className="rounded-xl border border-[#E4EAF1] bg-white p-5 text-sm text-[#738196]">
          The Student Invoice application form is for student accounts. Sign in with a student
          account to submit an application and see its list. HOD and instructor accounts can
          open Approval Requests from the sidebar.
        </div>
      ) : (
        <>
          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-[#193452]">Submit Application</h2>
                <p className="mt-1 text-xs text-[#738196]">
                  Accepted files: .docx and .pdf (up to 25 MB).
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setFormOpen((prev) => !prev);
                  setError("");
                }}
                className="rounded-lg bg-[#376DB2] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2C5A96] transition-colors"
              >
                {formOpen ? "Cancel" : "Submit Application"}
              </button>
            </div>

            {formOpen && (
              <form
                key={formKey}
                onSubmit={handleSubmit}
                className="mt-5 space-y-4 border-t border-[#E4EAF1] pt-5"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label
                      htmlFor="invoice-route"
                      className="block text-xs font-semibold text-[#243247]"
                    >
                      Approval route
                    </label>
                    <select
                      id="invoice-route"
                      value={route}
                      onChange={(event) => setRoute(event.target.value)}
                      className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                    >
                      {ROUTES.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label
                      htmlFor="invoice-file"
                      className="block text-xs font-semibold text-[#243247]"
                    >
                      Application file (.docx or .pdf)
                    </label>
                    <input
                      id="invoice-file"
                      type="file"
                      accept=".docx,.pdf"
                      onChange={(event) => setFile(event.target.files?.[0] || null)}
                      className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] file:mr-3 file:rounded-md file:border-0 file:bg-[#F1F5FA] file:px-3 file:py-1.5 file:text-xs file:text-[#243247]"
                    />
                  </div>
                </div>
                <p className="text-xs text-[#738196]">{routeHelp(route)}</p>
                <div>
                  <label className="flex items-center gap-2 text-sm font-medium text-[#243247]">
                    <input
                      type="checkbox"
                      checked={isUrgent}
                      onChange={(event) => {
                        setIsUrgent(event.target.checked);
                        if (!event.target.checked) setUrgencyReason("");
                      }}
                      className="h-4 w-4 rounded border-[#CBD7E6] text-[#B91C1C]"
                    />
                    This application is urgent
                  </label>
                  {isUrgent && (
                    <div className="mt-3">
                      <label
                        htmlFor="invoice-urgency-reason"
                        className="block text-xs font-semibold text-[#991B1B]"
                      >
                        Urgency reason (required)
                      </label>
                      <textarea
                        id="invoice-urgency-reason"
                        rows={2}
                        maxLength={200}
                        value={urgencyReason}
                        onChange={(event) => setUrgencyReason(event.target.value)}
                        placeholder="Short reason why this application is urgent"
                        className="mt-1.5 block w-full rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-sm text-[#243247] placeholder:text-[#991B1B]/60"
                      />
                      <p className="mt-1 text-xs text-[#738196]">
                        {urgencyReason.length}/200 characters
                      </p>
                    </div>
                  )}
                </div>
                <div>
                  <label
                    htmlFor="invoice-note"
                    className="block text-xs font-semibold text-[#243247]"
                  >
                    Note (optional)
                  </label>
                  <textarea
                    id="invoice-note"
                    rows={3}
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    placeholder="Short note for the approver"
                    className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                  />
                </div>
                <div className="flex flex-wrap justify-end gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setFormOpen(false);
                      setError("");
                    }}
                    className="rounded-lg border border-[#CBD7E6] bg-white px-4 py-2 text-sm font-semibold text-[#243247] hover:bg-[#F1F5FA] transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-[#376DB2] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2C5A96] disabled:opacity-60 transition-colors"
                  >
                    {submitting ? "Submitting..." : "Submit Application"}
                  </button>
                </div>
              </form>
            )}
          </section>

          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-[#193452]">My Applications</h2>
              {!loading && applications.length > 0 && (
                <span className="text-xs text-[#738196]">
                  {applications.length} application{applications.length === 1 ? "" : "s"}
                </span>
              )}
            </div>
            {loading ? (
              <p className="mt-4 text-sm text-[#738196]">Loading applications...</p>
            ) : applications.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
                No applications submitted yet.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {applications.map((app) => (
                  <div
                    key={app.id}
                    className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium text-[#193452] break-all">
                            {app.file_name}
                          </span>
                          {app.is_urgent && (
                            <span className="inline-block shrink-0 rounded bg-[#B91C1C] px-2 py-0.5 text-[10px] font-bold tracking-wide text-white">
                              URGENT
                            </span>
                          )}
                        </div>
                        {app.is_urgent && app.urgency_reason && (
                          <div className="text-xs text-[#991B1B]">
                            Urgency reason: {app.urgency_reason}
                          </div>
                        )}
                        <div className="text-xs text-[#738196]">
                          Route: {app.route_label || "HOD then Instructor"}
                        </div>
                        {app.hod_name && (
                          <div className="text-xs text-[#738196]">HOD: {app.hod_name}</div>
                        )}
                        {app.teacher_name && (
                          <div className="text-xs text-[#738196]">
                            Instructor: {app.teacher_name}
                            {app.teacher_type
                              ? ` (${INSTRUCTOR_TYPE_LABELS[app.teacher_type] || app.teacher_type})`
                              : ""}
                          </div>
                        )}
                        {app.note && (
                          <div className="text-xs text-[#243247]">Note: {app.note}</div>
                        )}
                      </div>
                      <StatusBadge status={app.status} />
                    </div>
                    {app.status === "Rejected" && app.rejection_note && (
                      <div className="mt-2 rounded-md border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]">
                        Rejection note: {app.rejection_note}
                      </div>
                    )}
                    <div className="mt-2 text-xs text-[#738196]">
                      Submitted: {formatDate(app.created_at)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
