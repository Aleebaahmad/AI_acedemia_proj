import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { isFacultyUser } from "../components/ProtectedRoute";
import { IconCheckCircle, IconShield, IconSparkle, IconUsers, LogoMark } from "../components/Icons";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { authApi } from "../services/api";
import { extractSupabaseCallbackParams } from "../services/supabase";

function AuthShell({ children, subtitle }) {
  return (
    <div className="min-h-screen bg-[#F7F9FC] flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <LogoMark className="h-9 w-9" />
            <span className="text-2xl font-bold tracking-tight text-[#193452]">AcademiaIQ</span>
          </Link>
          {subtitle && <p className="text-sm text-[#738196]">{subtitle}</p>}
        </div>
        <div className="iq-card p-6 sm:p-7 shadow-md">{children}</div>
        <div className="text-center">
          <Link to="/" className="text-xs font-semibold text-[#738196] hover:text-[#193452]">
            &larr; Back to AcademiaIQ Home
          </Link>
        </div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { login, supabaseConfig } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const initialPortal = searchParams.get("portal") === "faculty" ? "faculty" : "student";

  const [portal, setPortal] = useState(initialPortal);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [useSupabase, setUseSupabase] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const profile = await login({ email, password, useSupabase });
      const from = location.state?.from?.pathname;
      const target = from || (isFacultyUser(profile) ? "/faculty/dashboard" : "/dashboard");
      navigate(target, { replace: true });
    } catch (err) {
      setError(err.message || "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell subtitle="Sign in to your academic research workspace">
      {/* Portal Switcher */}
      <div className="grid grid-cols-2 gap-1.5 rounded-xl bg-[#F1F5FA] p-1 mb-5">
        <button
          type="button"
          onClick={() => setPortal("student")}
          className={`flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition-colors cursor-pointer ${
            portal === "student"
              ? "bg-white text-[#193452] shadow-sm"
              : "text-[#738196] hover:text-[#193452]"
          }`}
        >
          <IconSparkle className="h-3.5 w-3.5 text-[#376DB2]" />
          Student Login
        </button>
        <button
          type="button"
          onClick={() => setPortal("faculty")}
          className={`flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition-colors cursor-pointer ${
            portal === "faculty"
              ? "bg-white text-[#193452] shadow-sm"
              : "text-[#738196] hover:text-[#193452]"
          }`}
        >
          <IconUsers className="h-3.5 w-3.5 text-[#268B80]" />
          Faculty Login
        </button>
      </div>

      <h1 className="text-xl font-bold text-[#193452]">
        {portal === "faculty" ? "Faculty Portal Sign In" : "Student Portal Sign In"}
      </h1>
      <p className="mt-1 text-xs text-[#738196]">
        {portal === "faculty"
          ? "For verified Supervisors, Co-supervisors, HODs, Coordinators, and Administrators."
          : "Access your FYP proposals, novelty checks, duplication reports, and supervision status."}
      </p>

      {error && <div className="mt-4"><ErrorNotification message={error} onClose={() => setError("")} /></div>}

      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div>
          <label className="iq-label" htmlFor="login-email">Email Address</label>
          <input
            id="login-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder={portal === "faculty" ? "faculty@university.edu" : "student@university.edu"}
            className="iq-input"
          />
        </div>

        <div>
          <label className="iq-label" htmlFor="login-password">Password</label>
          <div className="relative">
            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              className="iq-input pr-16"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-[#738196] hover:text-[#193452] cursor-pointer"
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
        </div>

        {supabaseConfig?.enabled && (
          <label className="flex items-center gap-2 text-xs text-[#5B6B82] cursor-pointer">
            <input
              type="checkbox"
              checked={useSupabase}
              onChange={(e) => setUseSupabase(e.target.checked)}
              className="rounded border-[#E4EAF1]"
            />
            Authenticate using Supabase Auth
          </label>
        )}

        <button type="submit" disabled={submitting} className="iq-btn-primary w-full py-2.5">
          {submitting ? "Signing in..." : `Sign In to ${portal === "faculty" ? "Faculty" : "Student"} Portal`}
        </button>
      </form>

      <div className="mt-4 flex flex-col gap-2 text-center text-xs text-[#738196]">
        <Link to="/forgot-password" className="font-medium hover:text-[#376DB2]">
          Forgot password?
        </Link>
        {portal === "student" ? (
          <div>
            New student?{" "}
            <Link to="/register" className="font-semibold text-[#376DB2] hover:underline">
              Create Student Account
            </Link>
          </div>
        ) : (
          <div>
            Need faculty access?{" "}
            <Link to="/faculty-request" className="font-semibold text-[#268B80] hover:underline">
              Submit Faculty Access Request
            </Link>
          </div>
        )}
      </div>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { register, supabaseConfig } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [institution, setInstitution] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [useSupabase, setUseSupabase] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    setSubmitting(true);
    try {
      const result = await register({
        full_name: fullName,
        institution,
        email,
        password,
        useSupabase,
      });
      if (result.requiresEmailConfirmation) {
        setNotice("Account created. Please confirm your email via the verification link.");
      } else {
        navigate("/dashboard", { replace: true });
      }
    } catch (err) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell subtitle="Create a student research account">
      <div className="flex items-center justify-between gap-2 mb-3">
        <h1 className="text-xl font-bold text-[#193452]">Student Registration</h1>
        <span className="iq-badge border border-[#D4E2F3] bg-[#EEF4FB] text-[#376DB2]">Student Role</span>
      </div>
      <p className="text-xs text-[#738196]">
        Public registration creates a standard Student account. Faculty members must{" "}
        <Link to="/faculty-request" className="font-semibold text-[#268B80] hover:underline">
          request verified faculty access
        </Link>.
      </p>

      {error && <div className="mt-4"><ErrorNotification message={error} onClose={() => setError("")} /></div>}
      {notice && <div className="mt-4"><SuccessNotification message={notice} /></div>}

      <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
        <div>
          <label className="iq-label" htmlFor="reg-name">Full Name</label>
          <input
            id="reg-name"
            type="text"
            required
            minLength={2}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Ayesha Khan"
            className="iq-input"
          />
        </div>
        <div>
          <label className="iq-label" htmlFor="reg-inst">University / Department</label>
          <input
            id="reg-inst"
            type="text"
            value={institution}
            onChange={(e) => setInstitution(e.target.value)}
            placeholder="Computer Science Department"
            className="iq-input"
          />
        </div>
        <div>
          <label className="iq-label" htmlFor="reg-email">Academic Email</label>
          <input
            id="reg-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="student@university.edu"
            className="iq-input"
          />
        </div>
        <div>
          <label className="iq-label" htmlFor="reg-pass">Password (min 8 characters)</label>
          <div className="relative">
            <input
              id="reg-pass"
              type={showPassword ? "text" : "password"}
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Create a strong password"
              className="iq-input pr-16"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-[#738196] hover:text-[#193452] cursor-pointer"
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
        </div>
        {supabaseConfig?.enabled && (
          <label className="flex items-center gap-2 text-xs text-[#5B6B82] cursor-pointer">
            <input type="checkbox" checked={useSupabase} onChange={(e) => setUseSupabase(e.target.checked)} />
            Register via Supabase Auth
          </label>
        )}
        <button type="submit" disabled={submitting} className="iq-btn-primary w-full py-2.5">
          {submitting ? "Creating account..." : "Create Student Account"}
        </button>
      </form>

      <p className="mt-4 text-center text-xs text-[#738196]">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-[#376DB2] hover:underline">Sign In</Link>
      </p>
    </AuthShell>
  );
}

export function FacultyRequestPage() {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    institution: "",
    department: "",
    designation: "",
    requested_role: "supervisor",
    justification: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await authApi.facultyRequest(form);
      setSubmitted(true);
    } catch (err) {
      setError(err.message || "Unable to submit request.");
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <AuthShell subtitle="Faculty Verification Workflow">
        <div className="text-center space-y-3 py-2">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#ECFDF5] text-[#166534]">
            <IconCheckCircle className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-bold text-[#193452]">Request Submitted</h1>
          <p className="text-sm text-[#738196] leading-relaxed">
            Your faculty access request for <strong>{form.email}</strong> has been queued for
            administrator verification. Elevated privileges are never granted automatically.
          </p>
          <div className="pt-2">
            <Link to="/login?portal=faculty" className="iq-btn-primary">
              Return to Faculty Login
            </Link>
          </div>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell subtitle="Verified access for university faculty">
      <div className="flex items-start gap-2.5 rounded-xl border border-[#C4E7E2] bg-[#E8F5F3] p-3 mb-4 text-xs text-[#19635B]">
        <IconShield className="h-4 w-4 shrink-0 mt-0.5" />
        <span>
          Security policy: faculty accounts require administrator approval before sign-in access is enabled.
        </span>
      </div>

      <h1 className="text-xl font-bold text-[#193452]">Faculty Access Request</h1>
      {error && <div className="mt-3"><ErrorNotification message={error} onClose={() => setError("")} /></div>}

      <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="iq-label">Full Name *</label>
            <input required className="iq-input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Dr. Ahmed Raza" />
          </div>
          <div>
            <label className="iq-label">Designation</label>
            <input className="iq-input" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} placeholder="Assistant Professor" />
          </div>
        </div>
        <div>
          <label className="iq-label">Official Email *</label>
          <input type="email" required className="iq-input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="faculty@university.edu" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="iq-label">Department</label>
            <input className="iq-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} placeholder="Computer Science" />
          </div>
          <div>
            <label className="iq-label">Requested Role *</label>
            <select className="iq-input" value={form.requested_role} onChange={(e) => setForm({ ...form, requested_role: e.target.value })}>
              <option value="supervisor">Supervisor</option>
              <option value="co_supervisor">Co-supervisor</option>
              <option value="coordinator">FYP Coordinator</option>
              <option value="hod">HOD</option>
            </select>
          </div>
        </div>
        <div>
          <label className="iq-label">Password (min 8 chars) *</label>
          <input type="password" required minLength={8} className="iq-input" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Set password for approved account" />
        </div>
        <div>
          <label className="iq-label">Brief Verification Note</label>
          <textarea rows={2} className="iq-input" value={form.justification} onChange={(e) => setForm({ ...form, justification: e.target.value })} placeholder="Faculty ID, office, or assigned FYP supervision batch." />
        </div>
        <button type="submit" disabled={submitting} className="iq-btn-accent w-full py-2.5">
          {submitting ? "Submitting Request..." : "Submit Access Request"}
        </button>
      </form>
      <p className="mt-4 text-center text-xs text-[#738196]">
        Already approved?{" "}
        <Link to="/login?portal=faculty" className="font-semibold text-[#376DB2] hover:underline">Faculty Login</Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const { sendPasswordReset, supabaseConfig } = useAuth();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    setSubmitting(true);
    try {
      await sendPasswordReset(email);
      setNotice("If an account exists for that email, a password recovery link has been sent.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell subtitle="Password Recovery">
      <h1 className="text-xl font-bold text-[#193452]">Reset Password</h1>
      <p className="mt-1 text-xs text-[#738196]">
        {supabaseConfig?.enabled
          ? "Enter your email address to receive a recovery link."
          : "Local JWT mode is active. Contact your department administrator to reset your password."}
      </p>
      {error && <div className="mt-4"><ErrorNotification message={error} onClose={() => setError("")} /></div>}
      {notice && <div className="mt-4"><SuccessNotification message={notice} /></div>}
      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div>
          <label className="iq-label">Email Address</label>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="iq-input" placeholder="you@university.edu" />
        </div>
        <button type="submit" disabled={submitting || !supabaseConfig?.enabled} className="iq-btn-primary w-full py-2.5">
          {submitting ? "Sending..." : "Send Recovery Link"}
        </button>
      </form>
      <p className="mt-4 text-center text-xs text-[#738196]">
        <Link to="/login" className="font-semibold text-[#376DB2] hover:underline">Back to Sign In</Link>
      </p>
    </AuthShell>
  );
}

export function AuthCallbackPage() {
  const { completeCallbackToken, resetPassword } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [isRecovery, setIsRecovery] = useState(false);
  const [accessToken, setAccessToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const params = extractSupabaseCallbackParams();
    if (!params.accessToken) {
      setError(params.errorDescription || "No verification token found in callback URL.");
      return;
    }
    if (params.type === "recovery") {
      setIsRecovery(true);
      setAccessToken(params.accessToken);
      return;
    }
    completeCallbackToken(params.accessToken)
      .then(() => navigate("/dashboard", { replace: true }))
      .catch((err) => setError(err.message));
  }, [completeCallbackToken, navigate]);

  const handleReset = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await resetPassword(accessToken, newPassword);
      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AuthShell subtitle="Completing authentication">
      <h1 className="text-xl font-bold text-[#193452]">
        {isRecovery ? "Set New Password" : "Verifying Session"}
      </h1>
      {error && <div className="mt-4"><ErrorNotification message={error} /></div>}
      {isRecovery ? (
        <form onSubmit={handleReset} className="mt-4 space-y-4">
          <div>
            <label className="iq-label">New Password</label>
            <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="iq-input" />
          </div>
          <button type="submit" disabled={saving} className="iq-btn-primary w-full">
            {saving ? "Updating..." : "Update Password"}
          </button>
        </form>
      ) : (
        !error && <p className="mt-3 text-sm text-[#738196]">Redirecting to your workspace...</p>
      )}
    </AuthShell>
  );
}
