import { useEffect, useState } from "react";
import { authAdminApi } from "../services/api";

export default function AdminPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [savingId, setSavingId] = useState(null);

  useEffect(() => {
    authAdminApi.users().then(setUsers).catch((err) => setError(err.message)).finally(() => setLoading(false));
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

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-white">User & Role Management</h1><p className="mt-1 text-sm text-slate-400">Backend-enforced role assignment for platform access.</p></div>
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">{error}</div>}
      {loading ? <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">Loading users...</div> : (
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs text-slate-400"><tr><th className="p-4">User</th><th className="p-4">Institution</th><th className="p-4">Role</th></tr></thead>
            <tbody>{users.map((user) => (
              <tr key={user.id} className="border-b border-slate-800 last:border-0"><td className="p-4"><div className="font-medium text-white">{user.full_name}</div><div className="text-xs text-slate-500">{user.email}</div></td><td className="p-4 text-slate-300">{user.institution || "—"}</td><td className="p-4"><select disabled={savingId === user.id} value={user.role} onChange={(e) => changeRole(user.id, e.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"><option value="student">Student</option><option value="hod">HOD</option><option value="instructor">Instructor</option><option value="supervisor">Supervisor</option><option value="coordinator">FYP Coordinator</option><option value="administrator">Administrator</option></select></td></tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}
