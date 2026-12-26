import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { authApi } from "../services/api";

export default function SettingsPage() {
  const { user, refreshSession } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    institution: user?.institution || "",
    department: user?.department || "",
    bio: user?.bio || "",
    research_interests: user?.research_interests || "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      await authApi.updateProfile(form);
      await refreshSession();
      setSuccess("Profile settings saved.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Settings</h1>
        <p className="mt-1 text-sm text-[#738196]">Manage your profile details. Role assignments are strictly administrator-controlled.</p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      <form onSubmit={handleSave} className="iq-card p-6 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="iq-label">Full Name</label>
            <input required className="iq-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </div>
          <div>
            <label className="iq-label">Email (read-only)</label>
            <input disabled className="iq-input bg-[#F7F9FC] text-[#738196]" value={user?.email || ""} />
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="iq-label">Institution</label>
            <input className="iq-input" value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} />
          </div>
          <div>
            <label className="iq-label">Department</label>
            <input className="iq-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
          </div>
        </div>
        <div>
          <label className="iq-label">Research Interests (comma-separated)</label>
          <input className="iq-input" value={form.research_interests} onChange={(e) => setForm({ ...form, research_interests: e.target.value })} placeholder="NLP, Computer Vision, Federated Learning" />
        </div>
        <div>
          <label className="iq-label">Short Bio</label>
          <textarea rows={3} className="iq-input" value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
        </div>
        <div className="flex items-center justify-between pt-2 border-t border-[#E4EAF1]">
          <span className="text-xs text-[#738196]">Assigned role: <strong className="text-[#193452] capitalize">{user?.role}</strong></span>
          <button type="submit" disabled={saving} className="iq-btn-primary">
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
