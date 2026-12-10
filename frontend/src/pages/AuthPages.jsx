import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { extractSupabaseCallbackParams } from "../services/supabase";

export function LoginPage() {
  const { login, supabaseConfig } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || "/dashboard";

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
      await login({ email, password, useSupabase });
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8 shadow-xl">
        <Link to="/" className="text-sm font-semibold text-blue-400 hover:text-blue-300">
          &larr; Back to AcademiaIQ
        </Link>
        <h1 className="mt-4 text-2xl font-bold text-white">Researcher Sign In</h1>
        <p className="mt-1 text-sm text-slate-400">
          Access your research proposals, AI analyses, and reports.
        </p>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="researcher@university.edu"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 pr-16 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
              />
              <button type="button" onClick={() => setShowPassword((value) => !value)} className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-slate-400 hover:text-slate-200" aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? "Hide" : "Show"}</button>
            </div>
          </div>

          {supabaseConfig.enabled && (
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useSupabase}
                onChange={(e) => setUseSupabase(e.target.checked)}
                className="rounded border-slate-700 bg-slate-950"
              />
              Authenticate using Supabase Auth
            </label>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 transition-colors cursor-pointer"
          >
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-3 text-center text-sm">
          <Link to="/forgot-password" className="font-semibold text-slate-400 hover:text-blue-300">Forgot password?</Link>
        </p>
        <p className="mt-4 text-center text-sm text-slate-400">
          New to AcademiaIQ?{" "}
          <Link to="/register" className="font-semibold text-blue-400 hover:text-blue-300">
            Create an account
          </Link>
        </p>
      </div>
    </div>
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
        setNotice("Account created in Supabase. Please confirm your email via the callback link.");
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
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8 shadow-xl">
        <Link to="/" className="text-sm font-semibold text-blue-400 hover:text-blue-300">
          &larr; Back to AcademiaIQ
        </Link>
        <h1 className="mt-4 text-2xl font-bold text-white">Create Researcher Account</h1>
        <p className="mt-1 text-sm text-slate-400">
          Start submitting proposals and evaluating academic novelty.
        </p>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">
            {error}
          </div>
        )}
        {notice && (
          <div className="mt-4 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-300">
            {notice}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Dr. Amina Tariq"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Institution (Optional)
            </label>
            <input
              type="text"
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="Department of Computer Science"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="researcher@university.edu"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Password (8+ characters)
            </label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 pr-16 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
              />
              <button type="button" onClick={() => setShowPassword((value) => !value)} className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-slate-400 hover:text-slate-200" aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? "Hide" : "Show"}</button>
            </div>
          </div>

          {supabaseConfig.enabled && (
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useSupabase}
                onChange={(e) => setUseSupabase(e.target.checked)}
                className="rounded border-slate-700 bg-slate-950"
              />
              Register via Supabase Auth
            </label>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60 transition-colors cursor-pointer"
          >
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-blue-400 hover:text-blue-300">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const { sendPasswordReset, supabaseConfig } = useAuth();
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const handleReset = async (event) => {
    event.preventDefault();
    setError("");
    setNotice("");
    setSubmitting(true);
    try {
      await sendPasswordReset(email);
      setNotice("Password recovery instructions have been sent if this email is registered.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8 shadow-xl">
        <Link to="/login" className="text-sm font-semibold text-blue-400">&larr; Back to sign in</Link>
        <h1 className="mt-4 text-2xl font-bold text-white">Forgot Password</h1>
        <p className="mt-1 text-sm text-slate-400">Request a secure recovery link for your authenticated account.</p>
        {error && <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</div>}
        {notice && <div className="mt-4 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-300">{notice}</div>}
        <form onSubmit={handleReset} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
            <input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none" />
          </div>
          <button type="submit" disabled={submitting || !supabaseConfig.enabled} className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60">{submitting ? "Sending..." : "Send Recovery Link"}</button>
        </form>
      </div>
    </div>
  );
}

export function AuthCallbackPage() {
  const { completeCallbackToken, resetPassword } = useAuth();
  const navigate = useNavigate();
  const [statusMessage, setStatusMessage] = useState("Completing authentication callback...");
  const [error, setError] = useState("");
  const [recoveryToken, setRecoveryToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetting, setResetting] = useState(false);
  const [resetDone, setResetDone] = useState(false);

  useEffect(() => {
    const { error: cbError, accessToken, code } = extractSupabaseCallbackParams();

    if (cbError) {
      setError(cbError);
      return;
    }

    if (accessToken) {
      if (new URLSearchParams(window.location.search).get("mode") === "recovery") {
        setRecoveryToken(accessToken);
        setStatusMessage("Enter a new password for this account.");
      } else {
        completeCallbackToken(accessToken)
          .then(() => navigate("/dashboard", { replace: true }))
          .catch((err) => setError(err.message || "Failed to verify Supabase callback token."));
      }
      return;
    }

    if (code) {
      setStatusMessage(
        "Authorization code received. Configure PKCE exchange or sign in with your verified email and password."
      );
      return;
    }

    setError("No authentication token or callback parameters found in the URL.");
  }, [completeCallbackToken, navigate]);

  const handlePasswordReset = async (event) => {
    event.preventDefault();
    setError("");
    setResetting(true);
    try {
      await resetPassword(recoveryToken, newPassword);
      setResetDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 text-center space-y-4">
        <h1 className="text-xl font-bold text-white">Authentication Callback</h1>
        {error ? (
          <>
            <p className="text-sm text-rose-400">{error}</p>
            <Link
              to="/login"
              className="inline-block rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
            >
              Return to Sign In
            </Link>
          </>
        ) : recoveryToken ? (
          resetDone ? (
            <>
              <p className="text-sm text-emerald-300">Password updated successfully.</p>
              <Link to="/login" className="inline-block rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500">Sign In</Link>
            </>
          ) : (
            <form onSubmit={handlePasswordReset} className="space-y-4 text-left">
              <p className="text-sm text-slate-300">{statusMessage}</p>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">New Password</label>
                <input type="password" required minLength={8} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white focus:border-blue-500 focus:outline-none" />
              </div>
              <button type="submit" disabled={resetting} className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-500 disabled:opacity-60">{resetting ? "Updating..." : "Update Password"}</button>
            </form>
          )
        ) : (
          <p className="text-sm text-slate-300">{statusMessage}</p>
        )}
      </div>
    </div>
  );
}
