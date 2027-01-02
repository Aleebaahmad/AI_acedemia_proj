import { useCallback, useEffect, useState } from "react";
import { projectsApi, supervisorRequestsApi } from "../services/api";

const NO_EMAIL_MESSAGE =
  "This faculty member has no email address yet. Ask the administrator to add it.";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

function roleLabel(type) {
  return INSTRUCTOR_TYPE_LABELS[type] || "—";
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

export default function SupervisorRequestsPage() {
  const [options, setOptions] = useState({ instructors: [], co_supervisors: [] });
  const [requests, setRequests] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [file, setFile] = useState(null);
  const [form, setForm] = useState({
    project_id: "",
    instructor_id: "",
    co_supervisor_id: "",
  });

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      supervisorRequestsApi.options(),
      supervisorRequestsApi.list(),
      projectsApi.list().catch(() => []),
    ])
      .then(([opts, reqs, projRows]) => {
        setOptions(opts);
        setRequests(reqs);
        setProjects(projRows);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // The backend filters by the stored FYP role. Use its lists as-is.
  const supervisorOptions = options.instructors || [];
  const coSupervisorOptions = options.co_supervisors || [];

  const selectedSupervisor = supervisorOptions.find(
    (item) => String(item.id) === String(form.instructor_id)
  );
  const selectedCoSupervisor = coSupervisorOptions.find(
    (item) => String(item.id) === String(form.co_supervisor_id)
  );
  const samePerson = Boolean(
    form.instructor_id &&
      form.co_supervisor_id &&
      String(form.instructor_id) === String(form.co_supervisor_id)
  );
  const missingEmail =
    (Boolean(selectedSupervisor) && !selectedSupervisor.email) ||
    (Boolean(selectedCoSupervisor) && !selectedCoSupervisor.email);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!form.instructor_id) {
      setError("Choose a supervisor from the faculty list.");
      return;
    }
    if (!form.co_supervisor_id) {
      setError("Choose a co-supervisor from the faculty list.");
      return;
    }
    if (samePerson) {
      setError("The supervisor and co-supervisor must be different people.");
      return;
    }
    if (missingEmail) {
      setError(NO_EMAIL_MESSAGE);
      return;
    }
    setSubmitting(true);
    try {
      let payload;
      if (file) {
        payload = new FormData();
        payload.append("request_type", "fyp_supervisor");
        payload.append("route", "instructor_only");
        payload.append("supervisor_id", Number(form.instructor_id));
        payload.append("co_supervisor_id", Number(form.co_supervisor_id));
        if (form.project_id) {
          payload.append("project_id", Number(form.project_id));
        }
        payload.append("file", file);
      } else {
        payload = {
          request_type: "fyp_supervisor",
          route: "instructor_only",
          project_id: form.project_id ? Number(form.project_id) : null,
          supervisor_id: Number(form.instructor_id),
          co_supervisor_id: Number(form.co_supervisor_id),
        };
      }
      await supervisorRequestsApi.create(payload);
      setSuccess(
        "One request sent to the supervisor and the co-supervisor. Both must approve. Status: Pending at Instructor."
      );
      setForm({ project_id: "", instructor_id: "", co_supervisor_id: "" });
      setFile(null);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#193452]">FYP Supervisor Request</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Send one request to a supervisor and a co-supervisor at the same time. Both must approve.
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

      <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
        <h2 className="text-base font-semibold text-[#193452]">New FYP Supervisor Request</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="request-supervisor"
                className="block text-xs font-semibold text-[#243247]"
              >
                Supervisor
              </label>
              <select
                id="request-supervisor"
                required
                value={form.instructor_id}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, instructor_id: event.target.value }))
                }
                className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
              >
                <option value="">Choose a supervisor</option>
                {supervisorOptions.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                    {item.designation ? ` — ${item.designation}` : ""}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-xs text-[#738196]">
                Only faculty with the FYP role Supervisor can be a supervisor.
              </p>
            </div>
            <div>
              <label
                htmlFor="request-co-supervisor"
                className="block text-xs font-semibold text-[#243247]"
              >
                Co-supervisor
              </label>
              <select
                id="request-co-supervisor"
                required
                value={form.co_supervisor_id}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, co_supervisor_id: event.target.value }))
                }
                className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
              >
                <option value="">Choose a co-supervisor</option>
                {coSupervisorOptions.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                    {item.designation ? ` — ${item.designation}` : ""}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-xs text-[#738196]">
                Only faculty with the FYP role Co-supervisor can be a co-supervisor.
              </p>
            </div>
          </div>

          <div>
            <label
              htmlFor="request-file"
              className="block text-xs font-semibold text-[#243247]"
            >
              Proposal file (optional, .pdf or .docx, up to 25 MB)
            </label>
            <input
              id="request-file"
              type="file"
              accept=".pdf,.docx"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
              className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
            />
          </div>

          {samePerson && (
            <div className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]">
              The supervisor and co-supervisor must be different people.
            </div>
          )}

          {missingEmail && (
            <div className="rounded-lg border border-[#FDE68A] bg-[#FFFBEB] p-3 text-sm text-[#92400E]">
              {NO_EMAIL_MESSAGE}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={submitting || missingEmail || samePerson}
              className="rounded-lg bg-[#376DB2] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2C5A96] disabled:opacity-60 transition-colors"
            >
              {submitting ? "Sending..." : "Send Request"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
        <h2 className="text-base font-semibold text-[#193452]">My FYP Supervisor Requests</h2>
        {loading ? (
          <p className="mt-4 text-sm text-[#738196]">Loading requests...</p>
        ) : requests.length === 0 ? (
          <div className="mt-4 rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
            No supervisor requests yet.
          </div>
        ) : (
          <div className="mt-4 space-y-3">
            {requests.map((req) => (
              <div key={req.id} className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="font-medium text-[#193452]">{req.type_label}</div>
                    {req.project_title && (
                      <div className="text-xs font-semibold text-[#268B80]">
                        Project: {req.project_title}
                      </div>
                    )}
                    <div className="text-xs text-[#738196]">
                      Supervisor: {req.instructor_name || "—"}
                      {req.instructor_type ? ` (${roleLabel(req.instructor_type)})` : ""}
                    </div>
                    <div className="text-xs text-[#738196]">
                      Co-supervisor: {req.co_supervisor_name || "—"}
                      {req.co_supervisor_type ? ` (${roleLabel(req.co_supervisor_type)})` : ""}
                    </div>
                    {req.file_name && (
                      <div className="text-xs text-[#738196]">File: {req.file_name}</div>
                    )}
                  </div>
                  <span
                    className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${statusTone(
                      req.status
                    )}`}
                  >
                    {req.status}
                  </span>
                </div>
                {req.status === "Rejected" && req.rejection_note && (
                  <div className="mt-2 rounded-md border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]">
                    Rejection note: {req.rejection_note}
                  </div>
                )}
                <div className="mt-2 text-xs text-[#738196]">
                  Submitted: {formatDate(req.created_at)}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
