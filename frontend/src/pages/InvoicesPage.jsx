import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { invoicesApi } from "../services/api";

const MODULE_CARDS = [
  {
    key: "novelty",
    title: "FYP Novelty Detector",
    description: "Checks how new an FYP idea is against existing projects and research titles.",
    active: false,
  },
  {
    key: "duplication",
    title: "Research Duplication Detector",
    description: "Measures text overlap between a proposal and the existing project corpus.",
    active: false,
  },
  {
    key: "invoice",
    title: "Student Invoice",
    description:
      "Student application assistant. Upload an application and route it by email to the HOD and the teacher for approval.",
    active: true,
  },
];

function statusTone(status) {
  if (status === "Approved") return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
  if (status === "Rejected") return "bg-rose-500/15 text-rose-300 border-rose-500/30";
  if (status === "Pending with Teacher") return "bg-blue-500/15 text-blue-300 border-blue-500/30";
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
  const [teacherName, setTeacherName] = useState("");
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
      await invoicesApi.submit(file, teacherName.trim(), note.trim());
      setSuccess("Application submitted. The approval email was sent.");
      setFile(null);
      setTeacherName("");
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
          Student application assistant. Submit an application and track its email approval.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {MODULE_CARDS.map((card) => (
          <div
            key={card.key}
            className={`rounded-xl p-5 ${
              card.active
                ? "border border-blue-500/40 bg-slate-900"
                : "border border-slate-800 bg-slate-900/60"
            }`}
          >
            <div className="flex items-center justify-between gap-3">
              <h2
                className={`text-base font-semibold ${
                  card.active ? "text-white" : "text-slate-200"
                }`}
              >
                {card.title}
              </h2>
              <span
                className={`shrink-0 whitespace-nowrap rounded px-2 py-0.5 text-[11px] ${
                  card.active ? "bg-blue-600/20 text-blue-300" : "bg-slate-800 text-slate-400"
                }`}
              >
                {card.active ? "Active" : "Not active"}
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-400">{card.description}</p>
          </div>
        ))}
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
          account to submit an application and see its list.
        </div>
      ) : (
        <>
          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-white">Submit Application</h2>
                <p className="mt-1 text-xs text-slate-400">
                  Accepted files: .docx and .pdf. The document must include the full name of the
                  instructor or HOD it is addressed to.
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
                {formOpen ? "Close Form" : "Submit Application"}
              </button>
            </div>

            {formOpen && (
              <form key={formKey} onSubmit={handleSubmit} className="mt-5 space-y-4 border-t border-slate-800 pt-5">
                <div>
                  <label htmlFor="invoice-file" className="block text-xs font-semibold text-slate-300">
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
                <div>
                  <label htmlFor="invoice-teacher" className="block text-xs font-semibold text-slate-300">
                    Teacher to apply for
                  </label>
                  <input
                    id="invoice-teacher"
                    type="text"
                    value={teacherName}
                    onChange={(event) => setTeacherName(event.target.value)}
                    placeholder="Full name of the teacher (required when the document is addressed to an HOD)"
                    className="mt-1.5 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500"
                  />
                </div>
                <div>
                  <label htmlFor="invoice-note" className="block text-xs font-semibold text-slate-300">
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
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
                >
                  {submitting ? "Submitting..." : "Submit Application"}
                </button>
              </form>
            )}
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-base font-semibold text-white">My Applications</h2>
            {loading ? (
              <p className="mt-4 text-sm text-slate-400">Loading applications...</p>
            ) : applications.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
                No applications submitted yet.
              </div>
            ) : (
              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[640px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-800 text-xs uppercase tracking-wide text-slate-400">
                      <th className="py-2 pr-4 font-semibold">File</th>
                      <th className="py-2 pr-4 font-semibold">Recipient</th>
                      <th className="py-2 pr-4 font-semibold">Status</th>
                      <th className="py-2 font-semibold">Date</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {applications.map((app) => (
                      <tr key={app.id} className="align-top">
                        <td className="py-3 pr-4 text-slate-100">
                          <div className="font-medium break-all">{app.file_name}</div>
                          {app.note && (
                            <div className="mt-1 text-xs text-slate-400">Note: {app.note}</div>
                          )}
                        </td>
                        <td className="py-3 pr-4 text-slate-300">
                          <div>{app.recipient_name}</div>
                          <div className="text-xs text-slate-400">
                            {app.recipient_role === "hod" ? "HOD" : "Teacher"}
                            {app.teacher_name && app.recipient_role === "hod"
                              ? ` · Teacher: ${app.teacher_name}`
                              : ""}
                          </div>
                        </td>
                        <td className="py-3 pr-4">
                          <span
                            className={`inline-block rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                              app.status
                            )}`}
                          >
                            {app.status}
                          </span>
                          {app.status === "Rejected" && app.rejection_note && (
                            <div className="mt-2 text-xs text-rose-300">
                              Rejection note: {app.rejection_note}
                            </div>
                          )}
                        </td>
                        <td className="py-3 text-xs text-slate-400 whitespace-nowrap">
                          {formatDate(app.created_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
