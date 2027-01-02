import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi, getStoredToken, setStoredToken } from "../services/api";
import {
  getFrontendSupabaseConfig,
  requestPasswordReset,
  updateSupabasePassword,
  signInWithSupabase,
  signUpWithSupabase,
} from "../services/supabase";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authConfig, setAuthConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [configError, setConfigError] = useState("");
  const [sessionExpired, setSessionExpired] = useState(false);

  const refreshSession = useCallback(async () => {
    try {
      const cfg = await authApi.getConfig();
      setAuthConfig(cfg);
      setConfigError("");
    } catch (err) {
      setConfigError(err.message);
    }

    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }

    try {
      const profile = await authApi.me();
      setUser(profile);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  useEffect(() => {
    const handleSessionExpired = () => {
      setStoredToken(null);
      setUser(null);
      setSessionExpired(true);
    };
    window.addEventListener("academia-iq:session-expired", handleSessionExpired);
    return () => window.removeEventListener("academia-iq:session-expired", handleSessionExpired);
  }, []);

  const supabaseConfig = getFrontendSupabaseConfig(authConfig);

  const login = async ({ email, password, useSupabase = false }) => {
    if (useSupabase && supabaseConfig.enabled) {
      const session = await signInWithSupabase(supabaseConfig, { email, password });
      if (!session.access_token) {
        throw new Error("Supabase did not return an access token.");
      }
      setStoredToken(session.access_token);
      const profile = await authApi.me();
      setUser(profile);
      return profile;
    }

    const data = await authApi.login({ email, password });
    setStoredToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async ({ email, password, full_name, institution, useSupabase = false }) => {
    if (useSupabase && supabaseConfig.enabled) {
      const res = await signUpWithSupabase(supabaseConfig, {
        email,
        password,
        full_name,
        institution,
      });
      if (res.access_token) {
        setStoredToken(res.access_token);
        const profile = await authApi.me();
        setUser(profile);
        return { user: profile, requiresEmailConfirmation: false };
      }
      return { user: null, requiresEmailConfirmation: true };
    }

    const data = await authApi.register({ email, password, full_name, institution });
    setStoredToken(data.access_token);
    setUser(data.user);
    return { user: data.user, requiresEmailConfirmation: false };
  };

  const facultyRegister = async (payload) => {
    const data = await authApi.facultyRegister(payload);
    setStoredToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const completeCallbackToken = async (accessToken) => {
    setStoredToken(accessToken);
    const profile = await authApi.me();
    setUser(profile);
    return profile;
  };

  const sendPasswordReset = async (email, useSupabase = false) => {
    if (useSupabase && supabaseConfig.enabled) {
      await requestPasswordReset(supabaseConfig, email);
      return { message: "If an account exists for that email, a password reset link has been sent.", delivery_mode: "supabase" };
    }
    return authApi.forgotPassword(email);
  };

  const resetPassword = async (accessToken, password, useSupabase = false) => {
    if (useSupabase && supabaseConfig.enabled) {
      await updateSupabasePassword(supabaseConfig, accessToken, password);
      return { message: "Password updated successfully." };
    }
    return authApi.resetPassword(accessToken, password);
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setSessionExpired(false);
  };

  const acknowledgeSessionExpired = () => setSessionExpired(false);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        authConfig,
        supabaseConfig,
        configError,
        login,
        register,
        facultyRegister,
        logout,
        refreshSession,
        sessionExpired,
        acknowledgeSessionExpired,
        completeCallbackToken,
        sendPasswordReset,
        resetPassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider.");
  }
  return ctx;
}
