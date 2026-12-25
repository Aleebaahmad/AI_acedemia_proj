/**
 * Centralized API client for communicating with the FastAPI backend.
 */

const ENV_API = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/$/, "");
export const API_BASE_URL = ENV_API || "";

const TOKEN_STORAGE_KEY = "academia_iq_token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

function formatErrorDetail(payload, fallbackMessage) {
  if (!payload) return fallbackMessage;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail)) {
    return payload.detail
      .map((item) => {
        const loc = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
        return loc ? `${loc}: ${item.msg}` : item.msg;
      })
      .join("; ");
  }
  if (typeof payload.message === "string") return payload.message;
  return fallbackMessage;
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  const isFormData = options.body instanceof FormData;

  if (!isFormData && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      "Unable to reach the AcademiaIQ backend server. Verify FastAPI is running on port 8000."
    );
  }

  if (response.status === 204) {
    return null;
  }

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : await response.text();

  if (response.status === 401) {
    setStoredToken(null);
    if (typeof window !== "undefined") {
      window.dispatchEvent(new Event("academia-iq:session-expired"));
    }
  }

  if (!response.ok) {
    const message = isJson
      ? formatErrorDetail(data, `Request failed (${response.status})`)
      : `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const healthApi = {
  check: () => apiRequest("/health"),
};

export const authApi = {
  getConfig: () => apiRequest("/api/v1/auth/config"),
  register: (payload) =>
    apiRequest("/api/v1/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest("/api/v1/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => apiRequest("/api/v1/auth/me"),
};

export const dashboardApi = {
  summary: () => apiRequest("/api/v1/dashboard/summary"),
};

export const projectsApi = {
  list: () => apiRequest("/api/v1/projects"),
  get: (id) => apiRequest(`/api/v1/projects/${id}`),
  create: (payload) =>
    apiRequest("/api/v1/projects", { method: "POST", body: JSON.stringify(payload) }),
  update: (id, payload) =>
    apiRequest(`/api/v1/projects/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  analyze: (id) => apiRequest(`/api/v1/projects/${id}/analyze`, { method: "POST" }),
  remove: (id) => apiRequest(`/api/v1/projects/${id}`, { method: "DELETE" }),
};

export const analysisApi = {
  quick: (payload) =>
    apiRequest("/api/v1/analysis/quick", { method: "POST", body: JSON.stringify(payload) }),
  batch: () => apiRequest("/api/v1/analysis/batch", { method: "POST" }),
};

export const papersApi = {
  list: () => apiRequest("/api/v1/papers"),
  upload: (file, projectId) => {
    const formData = new FormData();
    formData.append("file", file);
    if (projectId) {
      formData.append("project_id", String(projectId));
    }
    return apiRequest("/api/v1/papers/upload", { method: "POST", body: formData });
  },
  remove: (id) => apiRequest(`/api/v1/papers/${id}`, { method: "DELETE" }),
};

export const reportsApi = {
  list: () => apiRequest("/api/v1/reports"),
  generate: (projectId) =>
    apiRequest(`/api/v1/reports/generate/${projectId}`, { method: "POST" }),
  remove: (id) => apiRequest(`/api/v1/reports/${id}`, { method: "DELETE" }),
  downloadUrl: (reportId) => `${API_BASE_URL}/api/v1/reports/${reportId}/download`,
};

export const feedbackApi = {
  list: () => apiRequest("/api/v1/feedback"),
  analytics: () => apiRequest("/api/v1/feedback/analytics"),
  coordinatorAnalytics: () => apiRequest("/api/v1/feedback/coordinator/analytics"),
  submit: (payload) =>
    apiRequest("/api/v1/feedback", { method: "POST", body: JSON.stringify(payload) }),
};

export const authAdminApi = {
  users: () => apiRequest("/api/v1/auth/users"),
  updateRole: (id, role) =>
    apiRequest(`/api/v1/auth/users/${id}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }),
};

export const invoicesApi = {
  list: () => apiRequest("/api/v1/invoices"),
  submit: (file, teacherName, note) => {
    const formData = new FormData();
    formData.append("file", file);
    if (teacherName) formData.append("teacher_name", teacherName);
    if (note) formData.append("note", note);
    return apiRequest("/api/v1/invoices/submit", { method: "POST", body: formData });
  },
  pending: () => apiRequest("/api/v1/invoices/pending"),
  approveById: (id) =>
    apiRequest(`/api/v1/invoices/applications/${id}/approve`, { method: "POST" }),
  rejectById: (id, note) =>
    apiRequest(`/api/v1/invoices/applications/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ note }),
    }),
  resend: (id) =>
    apiRequest(`/api/v1/invoices/applications/${id}/resend`, { method: "POST" }),
  actionInfo: (token) => apiRequest(`/api/v1/invoices/action/${token}`),
  approve: (token) =>
    apiRequest(`/api/v1/invoices/action/${token}/approve`, { method: "POST" }),
  reject: (token, note) =>
    apiRequest(`/api/v1/invoices/action/${token}/reject`, {
      method: "POST",
      body: JSON.stringify({ note }),
    }),
};
