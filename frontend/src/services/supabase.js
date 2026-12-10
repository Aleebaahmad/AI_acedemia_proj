/**
 * Supabase Auth GoTrue REST helpers & callback parser (no private keys stored on client).
 */

export function getFrontendSupabaseConfig(_backendConfig) {
  const envUrl = (import.meta.env.VITE_SUPABASE_URL || "").trim();
  const envKey = (import.meta.env.VITE_SUPABASE_ANON_KEY || "").trim();

  const url = envUrl;
  const anonKey = envKey;

  return {
    enabled: Boolean(url && anonKey),
    url: url.replace(/\/$/, ""),
    anonKey,
  };
}

export async function signUpWithSupabase(config, { email, password, full_name, institution }) {
  const redirectTo = `${window.location.origin}/auth/callback`;
  const resp = await fetch(`${config.url}/auth/v1/signup`, {
    method: "POST",
    headers: {
      apikey: config.anonKey,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email,
      password,
      data: { full_name, institution },
      options: { emailRedirectTo: redirectTo },
    }),
  });

  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.msg || data.error_description || data.message || "Supabase sign-up failed.");
  }
  return data;
}

export async function signInWithSupabase(config, { email, password }) {
  const resp = await fetch(`${config.url}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: {
      apikey: config.anonKey,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error_description || data.msg || data.message || "Supabase login failed.");
  }
  return data;
}

export async function requestPasswordReset(config, email) {
  const redirectTo = `${window.location.origin}/auth/callback?mode=recovery`;
  const resp = await fetch(`${config.url}/auth/v1/recover`, {
    method: "POST",
    headers: {
      apikey: config.anonKey,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, redirect_to: redirectTo }),
  });
  if (!resp.ok) {
    const data = await resp.json();
    throw new Error(data.msg || data.error_description || data.message || "Password recovery request failed.");
  }
}

export async function updateSupabasePassword(config, accessToken, password) {
  const resp = await fetch(`${config.url}/auth/v1/user`, {
    method: "PUT",
    headers: {
      apikey: config.anonKey,
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ password }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.msg || data.error_description || data.message || "Password reset failed.");
  }
  return data;
}

export function extractSupabaseCallbackParams() {
  const hash = window.location.hash.startsWith("#") ? window.location.hash.slice(1) : "";
  const hashParams = new URLSearchParams(hash);
  const queryParams = new URLSearchParams(window.location.search);

  const error =
    hashParams.get("error_description") ||
    queryParams.get("error_description") ||
    hashParams.get("error") ||
    queryParams.get("error");

  const accessToken = hashParams.get("access_token");
  const code = queryParams.get("code");

  return { error, accessToken, code };
}
