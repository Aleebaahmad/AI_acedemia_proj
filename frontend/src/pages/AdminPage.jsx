import { useEffect, useState } from "react";
import { authAdminApi } from "../services/api";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

export default function AdminPage() {
  const [users, setUsers] = useState([]);
  const [faculty, setFaculty] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [savingId, setSavingId] = useState(null);
  const [emailDrafts, setEmailDrafts] = useState({});
  const [savingFacultyId, setSavingFacultyId] = useState(null);

  useEffect(() => {
    Promise.all([authAdminApi.users(), authAdminApi.faculty()])
      .then(([userRows, facultyRows]) => {
        setUsers(userRows);
        setFaculty(facultyRows);
        const drafts = {};
        facultyRows.forEach((item) => {
          drafts[item.id] = item.email || "";
        });
        setEmailDrafts(drafts);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const changeRole = async (id, role) => {
    setSavingId(id);
    setError("");
    try {
      const updated = await authAdminApi.updateRole(id, role);
      setUsers((prev) => prev.map((user) => (user.id === id ? updated : user)));
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingId(null);
    }
  };

  const saveFacultyEmail = async (id) => {
    setSavingFacultyId(id);
    setError("");
    setSuccess("");
    try {
      const updated = await authAdminApi.updateFacultyEmail(id, emailDrafts[id] || "");
      setFaculty((prev) => prev.map((item) => (item.id === id ? updated : item)));
      setEmailDrafts((prev) => ({ ...prev, [id]: updated.email || "" }));
      setSuccess(`Email saved for ${updated.name}.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingFacultyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">User & Role Management</h1>
        <p className="mt-1 text-sm text-slate-400">
          Backend-enforced role assignment for platform access and faculty email addresses.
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
      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
          Loading users...
        </div>
      ) : (
        <>
          <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs text-slate-400">
                <tr>
                  <th className="p-4">User</th>
                  <th className="p-4">Institution</th>
                  <th className="p-4">Role</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id} className="border-b border-slate-800 last:border-0">
                    <td className="p-4">
                      <div className="font-medium text-white">{user.full_name}</div>
                      <div className="text-xs text-slate-500">{user.email}</div>
                    </td>
                    <td className="p-4 text-slate-300">{user.institution || "—"}</td>
                    <td className="p-4">
                      <select
                        disabled={savingId === user.id}
                        value={user.role}
                        onChange={(e) => changeRole(user.id, e.target.value)}
                        className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                      >
                        <option value="student">Student</option>
                        <option value="hod">HOD</option>
                        <option value="instructor">Instructor</option>
                        <option value="supervisor">Supervisor</option>
                        <option value="coordinator">FYP Coordinator</option>
                        <option value="administrator">Administrator</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-base font-semibold text-white">Faculty Emails</h2>
            <p className="mt-1 text-xs text-slate-400">
              Add an email address so students can send supervisor requests to that faculty member.
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-800 text-xs uppercase tracking-wide text-slate-400">
                    <th className="py-2 pr-4 font-semibold">Name</th>
                    <th className="py-2 pr-4 font-semibold">Designation</th>
                    <th className="py-2 pr-4 font-semibold">Role</th>
                    <th className="py-2 font-semibold">Email</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {faculty.map((item) => (
                    <tr key={item.id} className="align-middle">
                      <td className="py-2.5 pr-4 font-medium text-slate-100">{item.name}</td>
                      <td className="py-2.5 pr-4 text-xs text-slate-300">
                        {item.designation || "—"}
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-300">
                        {item.role === "hod"
                          ? `HOD / ${INSTRUCTOR_TYPE_LABELS[item.instructor_type] || "Supervisor"}`
                          : INSTRUCTOR_TYPE_LABELS[item.instructor_type] ||
                            item.instructor_type ||
                            "—"}
                      </td>
                      <td className="py-2.5">
                        <div className="flex items-center gap-2">
                          <input
                            type="email"
                            value={emailDrafts[item.id] ?? ""}
                            onChange={(event) =>
                              setEmailDrafts((prev) => ({
                                ...prev,
                                [item.id]: event.target.value,
                              }))
                            }
                            placeholder="name@university.edu"
                            className="w-full min-w-[180px] rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200 placeholder:text-slate-500"
                          />
                          <button
                            type="button"
                            disabled={savingFacultyId === item.id}
                            onClick={() => saveFacultyEmail(item.id)}
                            className="shrink-0 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
                          >
                            {savingFacultyId === item.id ? "Saving..." : "Save"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
