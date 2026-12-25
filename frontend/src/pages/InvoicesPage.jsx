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
    setSubmitting(true);
    try {
      await invoicesApi.submit(file, route, note.trim());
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
        <h1 className="text-2xl font-bold text-white">Student Invoice</h1>
        <p className="mt-1 text-sm text-slate-400">
          Submit an invoice application and track its email approval status.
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

      {!isStudent ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 text-sm text-slate-400">
          The Student Invoice application form is for student accounts. Sign in with a student
          account to submit an application and see its list. HOD and instructor accounts can
          open Approval Requests from the sidebar.
        </div>
      ) : (
        <>
          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-white">Submit Application</h2>
                <p className="mt-1 text-xs text-slate-400">
                  Accepted files: .docx and .pdf (up to 25 MB).
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setFormOpen((prev) => !prev);
                  setError("");
                }}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
              >
                {formOpen ? "Cancel" : "Submit Application"}
              </button>
            </div>

            {formOpen && (
              <form
                key={formKey}
                onSubmit={handleSubmit}
                className="mt-5 space-y-4 border-t border-slate-800 pt-5"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label
                      htmlFor="invoice-route"
                      className="block text-xs font-semibold text-slate-300"
                    >
                      Approval route
                    </label>
                    <select
                      id="invoice-route"
                      value={route}
                      onChange={(event) => setRoute(event.target.value)}
                      className="mt-1.5 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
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
                      className="block text-xs font-semibold text-slate-300"
                    >
                      Application file (.docx or .pdf)
                    </label>
                    <input
                      id="invoice-file"
                      type="file"
                      accept=".docx,.pdf"
                      onChange={(event) => setFile(event.target.files?.[0] || null)}
                      className="mt-1.5 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 file:mr-3 file:rounded-md file:border-0 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:text-slate-200"
                    />
                  </div>
                </div>
                <p className="text-xs text-slate-400">{routeHelp(route)}</p>
                <div>
                  <label
                    htmlFor="invoice-note"
                    className="block text-xs font-semibold text-slate-300"
                  >
                    Note (optional)
                  </label>
                  <textarea
                    id="invoice-note"
                    rows={3}
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    placeholder="Short note for the approver"
                    className="mt-1.5 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500"
                  />
                </div>
                <div className="flex flex-wrap justify-end gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setFormOpen(false);
                      setError("");
                    }}
                    className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
                  >
                    {submitting ? "Submitting..." : "Submit Application"}
                  </button>
                </div>
              </form>
            )}
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-white">My Applications</h2>
              {!loading && applications.length > 0 && (
                <span className="text-xs text-slate-400">
                  {applications.length} application{applications.length === 1 ? "" : "s"}
                </span>
              )}
            </div>
            {loading ? (
              <p className="mt-4 text-sm text-slate-400">Loading applications...</p>
            ) : applications.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
                No applications submitted yet.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {applications.map((app) => (
                  <div
                    key={app.id}
                    className="rounded-lg border border-slate-800 bg-slate-950 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="font-medium text-slate-100 break-all">
                          {app.file_name}
                        </div>
                        <div className="text-xs text-slate-400">
                          Route: {app.route_label || "HOD then Instructor"}
                        </div>
                        {app.hod_name && (
                          <div className="text-xs text-slate-400">HOD: {app.hod_name}</div>
                        )}
                        {app.teacher_name && (
                          <div className="text-xs text-slate-400">
                            Instructor: {app.teacher_name}
                            {app.teacher_type
                              ? ` (${INSTRUCTOR_TYPE_LABELS[app.teacher_type] || app.teacher_type})`
                              : ""}
                          </div>
                        )}
                        {app.note && (
                          <div className="text-xs text-slate-300">Note: {app.note}</div>
                        )}
                      </div>
                      <StatusBadge status={app.status} />
                    </div>
                    {app.status === "Rejected" && app.rejection_note && (
                      <div className="mt-2 rounded-md border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                        Rejection note: {app.rejection_note}
                      </div>
                    )}
                    <div className="mt-2 text-xs text-slate-500">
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
