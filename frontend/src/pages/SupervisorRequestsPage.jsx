import { useCallback, useEffect, useMemo, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { projectsApi, supervisorRequestsApi } from "../services/api";

const REQUEST_TYPES = [
  { value: "fyp_supervisor", label: "FYP supervisor" },
  { value: "research_supervisor", label: "Research supervisor" },
];

const ROUTES = [
  { value: "instructor_only", label: "Supervisor only" },
  { value: "hod_then_instructor", label: "HOD then Supervisor" },
];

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
  const { user } = useAuth();
  const role = (user?.role || "student").trim().toLowerCase();
  const isStudent = role === "student" || role === "researcher";

  const [options, setOptions] = useState({ instructors: [], hods: [] });
  const [requests, setRequests] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(isStudent);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");
  const [areaFilter, setAreaFilter] = useState("");
  const [form, setForm] = useState({
    request_type: "fyp_supervisor",
    route: "instructor_only",
    project_id: "",
    instructor_id: "",
    co_supervisor_id: "",
    hod_id: "",
    message: "",
  });

  const load = useCallback(() => {
    if (!isStudent) return;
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
  }, [isStudent]);

  useEffect(() => {
    load();
  }, [load]);

  const instructors = options.instructors || [];
  const hods = options.hods || [];

  const filteredFaculty = useMemo(() => {
    const nameQuery = search.trim().toLowerCase();
    const areaQuery = areaFilter.trim().toLowerCase();
    return instructors.filter((item) => {
      if (nameQuery && !(item.name || "").toLowerCase().includes(nameQuery)) return false;
      if (roleFilter !== "all" && item.instructor_type !== roleFilter) return false;
      if (areaQuery && !(item.area_of_interest || "").toLowerCase().includes(areaQuery)) {
        return false;
      }
      return true;
    });
  }, [instructors, search, roleFilter, areaFilter]);

  const supervisorOptions = instructors.filter((item) => item.instructor_type === "supervisor");
  const coSupervisorOptions = instructors.filter(
    (item) => String(item.id) !== String(form.instructor_id)
  );

  const selectedSupervisor = instructors.find(
    (item) => String(item.id) === String(form.instructor_id)
  );
  const selectedHod = hods.find((item) => String(item.id) === String(form.hod_id));
  const supervisorHasNoEmail = Boolean(selectedSupervisor) && !selectedSupervisor.email;
  const hodHasNoEmail =
    form.route === "hod_then_instructor" && Boolean(selectedHod) && !selectedHod.email;
  const missingEmail = supervisorHasNoEmail || hodHasNoEmail;

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!form.instructor_id) {
      setError("Choose a supervisor from the faculty list.");
      return;
    }
    if (form.route === "hod_then_instructor" && !form.hod_id) {
      setError("Choose the HOD for the HOD then Supervisor route.");
      return;
    }
    if (missingEmail) {
      setError(NO_EMAIL_MESSAGE);
      return;
    }
    if (!form.message.trim()) {
      setError("Please write a short message for the supervisor.");
      return;
    }
    setSubmitting(true);
    try {
      const created = await supervisorRequestsApi.create({
        request_type: form.request_type,
        route: form.route,
        project_id: form.project_id ? Number(form.project_id) : null,
        instructor_id: Number(form.instructor_id),
        co_supervisor_id: form.co_supervisor_id ? Number(form.co_supervisor_id) : null,
        hod_id: form.route === "hod_then_instructor" ? Number(form.hod_id) : null,
        message: form.message.trim(),
      });
      setSuccess(
        created.status === "Pending at HOD"
          ? `${created.type_label} request sent to the HOD. Status: Pending at HOD.`
          : `${created.type_label} request sent to the supervisor. Status: Pending at Instructor.`
      );
      setForm((prev) => ({
        ...prev,
        project_id: "",
        instructor_id: "",
        co_supervisor_id: "",
        hod_id: "",
        message: "",
      }));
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
        <h1 className="text-2xl font-bold text-[#193452]">Supervisor Requests</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Choose a supervisor for your FYP or Research project, pick a co-supervisor if needed, and
          track your requests.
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
          This page is for student accounts. HOD and instructor accounts can open Approval Requests
          from the sidebar.
        </div>
      ) : (
        <>
          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-[#193452]">Faculty List</h2>
                <p className="mt-1 text-xs text-[#738196]">
                  Supervisor / Co-supervisor can be picked as either role. Co-supervisor can only
                  be picked as Co-supervisor.
                </p>
              </div>
              <span className="text-xs text-[#738196]">
                {filteredFaculty.length} of {instructors.length} faculty
              </span>
            </div>

            <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label htmlFor="faculty-search" className="block text-xs font-semibold text-[#243247]">
                  Search by name
                </label>
                <input
                  id="faculty-search"
                  type="search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="e.g., Dr. Ali"
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                />
              </div>
              <div>
                <label htmlFor="faculty-role" className="block text-xs font-semibold text-[#243247]">
                  Filter by role
                </label>
                <select
                  id="faculty-role"
                  value={roleFilter}
                  onChange={(event) => setRoleFilter(event.target.value)}
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                >
                  <option value="all">All roles</option>
                  <option value="supervisor">Supervisor</option>
                  <option value="co_supervisor">Co-supervisor</option>
                </select>
              </div>
              <div>
                <label htmlFor="faculty-area" className="block text-xs font-semibold text-[#243247]">
                  Filter by area keyword
                </label>
                <input
                  id="faculty-area"
                  type="search"
                  value={areaFilter}
                  onChange={(event) => setAreaFilter(event.target.value)}
                  placeholder="e.g., NLP, cyber security"
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                />
              </div>
            </div>

            {loading ? (
              <p className="mt-4 text-sm text-[#738196]">Loading faculty...</p>
            ) : filteredFaculty.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
                No faculty match these filters.
              </div>
            ) : (
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E4EAF1] text-xs uppercase tracking-wide text-[#738196]">
                      <th className="py-2 pr-4 font-semibold">Name</th>
                      <th className="py-2 pr-4 font-semibold">Designation</th>
                      <th className="py-2 pr-4 font-semibold">Role</th>
                      <th className="py-2 font-semibold">Area of Interest</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E4EAF1]">
                    {filteredFaculty.map((item) => (
                      <tr key={item.id} className="align-top">
                        <td className="py-2.5 pr-4">
                          <div className="font-medium text-[#193452]">{item.name}</div>
                          <div className="text-xs text-[#738196]">
                            {item.email ? item.email : "No email yet"}
                          </div>
                        </td>
                        <td className="py-2.5 pr-4 text-xs text-[#243247]">
                          {item.designation || "—"}
                        </td>
                        <td className="py-2.5 pr-4 text-xs text-[#243247]">
                          {roleLabel(item.instructor_type)}
                        </td>
                        <td className="py-2.5 text-xs text-[#243247]">
                          {item.area_of_interest || "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <h2 className="text-base font-semibold text-[#193452]">New Supervisor Request</h2>
            <form onSubmit={handleSubmit} className="mt-4 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="md:col-span-2">
                  <label htmlFor="request-project" className="block text-xs font-semibold text-[#243247]">
                    Link to FYP / Research Project (recommended)
                  </label>
                  <select
                    id="request-project"
                    value={form.project_id}
                    onChange={(event) => setForm({ ...form, project_id: event.target.value })}
                    className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                  >
                    <option value="">Select one of your projects (optional)</option>
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.title} ({p.domain})
                      </option>
                    ))}
                  </select>
                  <p className="mt-1 text-xs text-[#738196]">
                    Linking a project lets your supervisor review your proposal and automatically tracks progress once accepted.
                  </p>
                </div>
                <div>
                  <label htmlFor="request-type" className="block text-xs font-semibold text-[#243247]">
                    Request type
                  </label>
                  <select
                    id="request-type"
                    value={form.request_type}
                    onChange={(event) => setForm({ ...form, request_type: event.target.value })}
                    className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                  >
                    {REQUEST_TYPES.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="request-route" className="block text-xs font-semibold text-[#243247]">
                    Approval route
                  </label>
                  <select
                    id="request-route"
                    value={form.route}
                    onChange={(event) => setForm({ ...form, route: event.target.value })}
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
                    htmlFor="request-supervisor"
                    className="block text-xs font-semibold text-[#243247]"
                  >
                    Supervisor
                  </label>
                  <select
                    id="request-supervisor"
                    value={form.instructor_id}
                    onChange={(event) =>
                      setForm({ ...form, instructor_id: event.target.value, co_supervisor_id: "" })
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
                    Only faculty with role Supervisor / Co-supervisor can be a supervisor.
                  </p>
                </div>
                <div>
                  <label
                    htmlFor="request-co-supervisor"
                    className="block text-xs font-semibold text-[#243247]"
                  >
                    Co-supervisor (optional)
                  </label>
                  <select
                    id="request-co-supervisor"
                    value={form.co_supervisor_id}
                    onChange={(event) =>
                      setForm({ ...form, co_supervisor_id: event.target.value })
                    }
                    className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                  >
                    <option value="">No co-supervisor</option>
                    {coSupervisorOptions.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name} ({roleLabel(item.instructor_type)})
                      </option>
                    ))}
                  </select>
                </div>
                {form.route === "hod_then_instructor" && (
                  <div className="md:col-span-2">
                    <label htmlFor="request-hod" className="block text-xs font-semibold text-[#243247]">
                      HOD
                    </label>
                    <select
                      id="request-hod"
                      value={form.hod_id}
                      onChange={(event) => setForm({ ...form, hod_id: event.target.value })}
                      className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                    >
                      <option value="">Choose the HOD</option>
                      {hods.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.name}
                          {item.designation ? ` — ${item.designation}` : ""}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>

              {missingEmail && (
                <div className="rounded-lg border border-[#FDE68A] bg-[#FFFBEB] p-3 text-sm text-[#92400E]">
                  {NO_EMAIL_MESSAGE}
                </div>
              )}

              <div>
                <label htmlFor="request-message" className="block text-xs font-semibold text-[#243247]">
                  Short message
                </label>
                <textarea
                  id="request-message"
                  rows={3}
                  maxLength={2000}
                  value={form.message}
                  onChange={(event) => setForm({ ...form, message: event.target.value })}
                  placeholder="Write a short message for the supervisor"
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                />
              </div>
              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={submitting || missingEmail}
                  className="rounded-lg bg-[#376DB2] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2C5A96] disabled:opacity-60 transition-colors"
                >
                  {submitting ? "Sending..." : "Send Request"}
                </button>
              </div>
            </form>
          </section>

          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <h2 className="text-base font-semibold text-[#193452]">My Supervisor Requests</h2>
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
                          Route: {req.route_label}
                        </div>
                        {req.hod_name && (
                          <div className="text-xs text-[#738196]">HOD: {req.hod_name}</div>
                        )}
                        <div className="text-xs text-[#738196]">
                          Supervisor: {req.instructor_name || "—"}
                          {req.instructor_type
                            ? ` (${roleLabel(req.instructor_type)})`
                            : ""}
                        </div>
                        {req.co_supervisor_name && (
                          <div className="text-xs text-[#738196]">
                            Co-supervisor: {req.co_supervisor_name}
                            {req.co_supervisor_type
                              ? ` (${roleLabel(req.co_supervisor_type)})`
                              : ""}
                          </div>
                        )}
                        <div className="text-xs text-[#243247]">Message: {req.message}</div>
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
        </>
      )}
    </div>
  );
}
