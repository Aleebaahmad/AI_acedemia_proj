import { useEffect, useState } from "react";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { authAdminApi } from "../services/api";

const INSTRUCTOR_TYPE_LABELS = {
  supervisor: "Supervisor / Co-supervisor",
  co_supervisor: "Co-supervisor",
};

export default function AdminPage() {
  const [users, setUsers] = useState([]);
  const [faculty, setFaculty] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [savingId, setSavingId] = useState(null);
  const [emailDrafts, setEmailDrafts] = useState({});
  const [savingFacultyId, setSavingFacultyId] = useState(null);
  const [busyReqId, setBusyReqId] = useState(null);

  const loadAll = () => {
    setLoading(true);
    Promise.all([
      authAdminApi.users(),
      authAdminApi.faculty(),
      authAdminApi.facultyRequests().catch(() => []),
    ])
      .then(([userRows, facultyRows, reqRows]) => {
        setUsers(userRows);
        setFaculty(facultyRows);
        setRequests(reqRows);
        const drafts = {};
        facultyRows.forEach((item) => {
          drafts[item.id] = item.email || "";
        });
        setEmailDrafts(drafts);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const changeRole = async (id, role) => {
    setSavingId(id);
    setError("");
    setSuccess("");
    try {
      const updated = await authAdminApi.updateRole(id, role);
      setUsers((prev) => prev.map((user) => (user.id === id ? updated : user)));
      setSuccess(`Updated role for ${updated.full_name} to ${updated.role}.`);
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

  const handleRequestDecision = async (req, action) => {
    setBusyReqId(req.id);
    setError("");
    setSuccess("");
    try {
      if (action === "approve") {
        await authAdminApi.approveFacultyRequest(req.id, { assigned_role: req.requested_role });
        setSuccess(`Approved faculty account for ${req.full_name} (${req.requested_role}).`);
      } else {
        await authAdminApi.rejectFacultyRequest(req.id, { note: "Rejected by administrator." });
        setSuccess(`Rejected faculty request for ${req.full_name}.`);
      }
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyReqId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Users, Roles &amp; Faculty Verification</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Approve verified faculty access requests, assign backend-enforced roles, and manage faculty directory email addresses.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading administration panel...</div>
      ) : (
        <>
          {/* Pending Faculty Access Requests */}
          <section className="iq-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[#E4EAF1] flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#193452]">Faculty Access Requests</h2>
              <StatusPill status={`${requests.filter((r) => r.status === "pending").length} pending`} />
            </div>
            {requests.length === 0 ? (
              <div className="p-6 text-center text-xs text-[#738196]">No faculty access requests submitted.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F7F9FC] border-b border-[#E4EAF1] text-[#738196]">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Applicant</th>
                      <th className="px-4 py-3 font-semibold">Requested Role</th>
                      <th className="px-4 py-3 font-semibold">Department</th>
                      <th className="px-4 py-3 font-semibold">Status</th>
                      <th className="px-5 py-3 font-semibold text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E4EAF1]">
                    {requests.map((req) => (
                      <tr key={req.id} className="hover:bg-[#F7F9FC]">
                        <td className="px-5 py-3">
                          <div className="font-semibold text-[#193452]">{req.full_name}</div>
                          <div className="text-[#738196]">{req.email}</div>
                        </td>
                        <td className="px-4 py-3 capitalize">{req.requested_role.replace(/_/g, " ")}</td>
                        <td className="px-4 py-3 text-[#5B6B82]">{req.department || req.institution || "—"}</td>
                        <td className="px-4 py-3"><StatusPill status={req.status} /></td>
                        <td className="px-5 py-3 text-right space-x-2 whitespace-nowrap">
                          {req.status === "pending" && (
                            <>
                              <button
                                type="button"
                                disabled={busyReqId === req.id}
                                onClick={() => handleRequestDecision(req, "approve")}
                                className="iq-btn-accent py-1 px-2.5 text-xs"
                              >
                                Approve
                              </button>
                              <button
                                type="button"
                                disabled={busyReqId === req.id}
                                onClick={() => handleRequestDecision(req, "reject")}
                                className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1 text-xs font-semibold text-[#B91C1C] cursor-pointer"
                              >
                                Reject
                              </button>
                            </>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* Users & Role Management */}
          <section className="iq-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[#E4EAF1]">
              <h2 className="text-sm font-bold text-[#193452]">Registered Accounts ({users.length})</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#F7F9FC] border-b border-[#E4EAF1] text-[#738196]">
                  <tr>
                    <th className="px-5 py-3 font-semibold">User</th>
                    <th className="px-4 py-3 font-semibold">Institution</th>
                    <th className="px-5 py-3 font-semibold">Role</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E4EAF1]">
                  {users.map((user) => (
                    <tr key={user.id} className="hover:bg-[#F7F9FC]">
                      <td className="px-5 py-3">
                        <div className="font-semibold text-[#193452]">{user.full_name}</div>
                        <div className="text-[#738196]">{user.email}</div>
                      </td>
                      <td className="px-4 py-3 text-[#5B6B82]">{user.institution || "—"}</td>
                      <td className="px-5 py-3">
                        <select
                          className="iq-input w-44 py-1.5 text-xs"
                          disabled={savingId === user.id}
                          value={user.role}
                          onChange={(e) => changeRole(user.id, e.target.value)}
                        >
                          <option value="student">Student</option>
                          <option value="supervisor">Supervisor</option>
                          <option value="co_supervisor">Co-supervisor</option>
                          <option value="instructor">Instructor</option>
                          <option value="hod">HOD</option>
                          <option value="coordinator">FYP Coordinator</option>
                          <option value="administrator">Administrator</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Faculty Directory Email Management (preserved from friend's work) */}
          <section className="iq-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[#E4EAF1]">
              <h2 className="text-sm font-bold text-[#193452]">Faculty Directory Email Management</h2>
              <p className="text-xs text-[#738196] mt-0.5">Configure institutional emails used by invoice and supervisor request approvals.</p>
            </div>
            {faculty.length === 0 ? (
              <div className="p-6 text-center text-xs text-[#738196]">No faculty directory entries found yet.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F7F9FC] border-b border-[#E4EAF1] text-[#738196]">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Faculty Member</th>
                      <th className="px-4 py-3 font-semibold">Type</th>
                      <th className="px-4 py-3 font-semibold">Email Address</th>
                      <th className="px-5 py-3 font-semibold text-right">Save</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E4EAF1]">
                    {faculty.map((item) => (
                      <tr key={item.id} className="hover:bg-[#F7F9FC]">
                        <td className="px-5 py-3">
                          <div className="font-semibold text-[#193452]">{item.name}</div>
                          <div className="text-[#738196]">{item.designation || item.role}</div>
                        </td>
                        <td className="px-4 py-3 text-[#5B6B82]">
                          {INSTRUCTOR_TYPE_LABELS[item.instructor_type] || item.instructor_type || "—"}
                        </td>
                        <td className="px-4 py-3">
                          <input
                            type="email"
                            className="iq-input py-1.5 text-xs min-w-[220px]"
                            value={emailDrafts[item.id] ?? ""}
                            placeholder="faculty@university.edu"
                            onChange={(e) => setEmailDrafts((prev) => ({ ...prev, [item.id]: e.target.value }))}
                          />
                        </td>
                        <td className="px-5 py-3 text-right">
                          <button
                            type="button"
                            disabled={savingFacultyId === item.id}
                            onClick={() => saveFacultyEmail(item.id)}
                            className="iq-btn-secondary py-1.5 px-3 text-xs"
                          >
                            {savingFacultyId === item.id ? "Saving..." : "Save"}
                          </button>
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
