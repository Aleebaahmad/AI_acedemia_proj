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

export async function downloadWithAuth(path) {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { headers });
  } catch {
    throw new Error(
      "Unable to reach the AcademiaIQ backend server. Verify FastAPI is running on port 8000."
    );
  }
  if (!response.ok) {
    let message = `Download failed (${response.status})`;
    try {
      const data = await response.json();
      message = formatErrorDetail(data, message);
    } catch {
      // Keep the default message when the error body is not JSON.
    }
    throw new Error(message);
  }
  return response.blob();
}

export const healthApi = {
  check: () => apiRequest("/health"),
};

export const authApi = {
  getConfig: () => apiRequest("/api/v1/auth/config"),
  register: (payload) =>
    apiRequest("/api/v1/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  facultyRegister: (payload) =>
    apiRequest("/api/v1/auth/faculty-register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest("/api/v1/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => apiRequest("/api/v1/auth/me"),
  updateProfile: (payload) =>
    apiRequest("/api/v1/auth/profile", { method: "PATCH", body: JSON.stringify(payload) }),
  facultyRequest: (payload) =>
    apiRequest("/api/v1/auth/faculty-request", { method: "POST", body: JSON.stringify(payload) }),
  forgotPassword: (email) =>
    apiRequest("/api/v1/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) }),
  validateResetToken: (token) =>
    apiRequest(`/api/v1/auth/reset-password/validate?token=${encodeURIComponent(token)}`),
  resetPassword: (token, newPassword) =>
    apiRequest("/api/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, new_password: newPassword }),
    }),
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
  revisions: (id) => apiRequest(`/api/v1/projects/${id}/revisions`),
  reviews: (id) => apiRequest(`/api/v1/projects/${id}/reviews`),
  supervisionNotes: (id) => apiRequest(`/api/v1/faculty/supervision/${id}/notes`),
  documents: (id) => apiRequest(`/api/v1/faculty/supervision/${id}/documents`),
  submitUpdate: (id, payload) =>
    apiRequest(`/api/v1/projects/${id}/updates`, { method: "POST", body: JSON.stringify(payload) }),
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
  externalSearch: (payload) =>
    apiRequest("/api/v1/papers/external/search", { method: "POST", body: JSON.stringify(payload) }),
  externalImport: (payload) =>
    apiRequest("/api/v1/papers/external/import", { method: "POST", body: JSON.stringify(payload) }),
  remove: (id) => apiRequest(`/api/v1/papers/${id}`, { method: "DELETE" }),
};

export const repositoryApi = {
  search: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest(`/api/v1/repository${suffix}`);
  },
};

export const gapsApi = {
  explore: (domain = "") =>
    apiRequest(`/api/v1/research-gaps${domain ? `?domain=${encodeURIComponent(domain)}` : ""}`),
};

export const assistantApi = {
  suggest: (payload) =>
    apiRequest("/api/v1/assistant/suggest", { method: "POST", body: JSON.stringify(payload) }),
};

export const notificationsApi = {
  list: () => apiRequest("/api/v1/notifications"),
  markRead: (id) => apiRequest(`/api/v1/notifications/${id}/read`, { method: "PATCH" }),
  markAllRead: () => apiRequest("/api/v1/notifications/read-all", { method: "POST" }),
};

export const portfolioApi = {
  get: () => apiRequest("/api/v1/portfolio"),
};

export const facultyApi = {
  dashboard: () => apiRequest("/api/v1/faculty/dashboard"),
  proposals: (statusFilter = "") =>
    apiRequest(`/api/v1/faculty/proposals${statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : ""}`),
  reviewProposal: (projectId, payload) =>
    apiRequest(`/api/v1/faculty/proposals/${projectId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  students: () => apiRequest("/api/v1/faculty/students"),
  notes: (projectId) => apiRequest(`/api/v1/faculty/supervision/${projectId}/notes`),
  addNote: (projectId, payload) =>
    apiRequest(`/api/v1/faculty/supervision/${projectId}/notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateNote: (projectId, noteId, payload) =>
    apiRequest(`/api/v1/faculty/supervision/${projectId}/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  projectDocuments: (projectId) => apiRequest(`/api/v1/faculty/supervision/${projectId}/documents`),
  updateProgress: (projectId, payload) =>
    apiRequest(`/api/v1/faculty/proposals/${projectId}/progress`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  supervisionRequests: (statusFilter = "") =>
    apiRequest(`/api/v1/faculty/supervision-requests${statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : ""}`),
  decideSupervisionRequest: (requestId, payload) =>
    apiRequest(`/api/v1/faculty/supervision-requests/${requestId}/decision`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  decisionHistory: () => apiRequest("/api/v1/faculty/decision-history"),
  analytics: () => apiRequest("/api/v1/faculty/analytics"),
  directory: () => apiRequest("/api/v1/faculty/directory"),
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
  updateRole: (id, role, secondaryRoles) =>
    apiRequest(`/api/v1/auth/users/${id}/role`, {
      method: "PATCH",
      body: JSON.stringify(
        secondaryRoles !== undefined ? { role, secondary_roles: secondaryRoles } : { role }
      ),
    }),
  faculty: () => apiRequest("/api/v1/auth/faculty"),
  updateFacultyEmail: (id, email) =>
    apiRequest(`/api/v1/auth/faculty/${id}/email`, {
      method: "PATCH",
      body: JSON.stringify({ email }),
    }),
  facultyRequests: () => apiRequest("/api/v1/auth/faculty-requests"),
  approveFacultyRequest: (id, payload) =>
    apiRequest(`/api/v1/auth/faculty-requests/${id}/approve`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  rejectFacultyRequest: (id, payload) =>
    apiRequest(`/api/v1/auth/faculty-requests/${id}/reject`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

export const invoicesApi = {
  list: () => apiRequest("/api/v1/invoices"),
  submit: (file, route, isUrgent = false, urgencyReason = "") => {
    const formData = new FormData();
    formData.append("file", file);
    if (route) formData.append("route", route);
    formData.append("is_urgent", isUrgent ? "true" : "false");
    if (isUrgent && urgencyReason) formData.append("urgency_reason", urgencyReason);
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
  downloadFile: (id) => downloadWithAuth(`/api/v1/invoices/applications/${id}/file`),
  actionInfo: (token) => apiRequest(`/api/v1/invoices/action/${token}`),
  approve: (token) =>
    apiRequest(`/api/v1/invoices/action/${token}/approve`, { method: "POST" }),
  reject: (token, note) =>
    apiRequest(`/api/v1/invoices/action/${token}/reject`, {
      method: "POST",
      body: JSON.stringify({ note }),
    }),
};

export const approvalsApi = {
  pending: (urgentOnly = false) =>
    apiRequest(`/api/v1/approvals/pending${urgentOnly ? "?urgent_only=true" : ""}`),
  counts: () => apiRequest("/api/v1/approvals/counts"),
  markUrgent: (id, reason) =>
    apiRequest(`/api/v1/approvals/invoice/${id}/mark-urgent`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  urgentToInstructor: (id, reason) =>
    apiRequest(`/api/v1/approvals/invoice/${id}/urgent-to-instructor`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  approve: (requestType, id) =>
    apiRequest(`/api/v1/approvals/${requestType}/${id}/approve`, { method: "POST" }),
  reject: (requestType, id, note) =>
    apiRequest(`/api/v1/approvals/${requestType}/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ note }),
    }),
  resend: (requestType, id) =>
    apiRequest(`/api/v1/approvals/${requestType}/${id}/resend`, { method: "POST" }),
};

export const supervisorRequestsApi = {
  list: () => apiRequest("/api/v1/fyp-supervisor-requests"),
  options: () => apiRequest("/api/v1/fyp-supervisor-requests/options"),
  create: (payload) =>
    apiRequest("/api/v1/fyp-supervisor-requests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

export const researchRequestsApi = {
  faculty: () => apiRequest("/api/v1/research-requests/faculty"),
  list: () => apiRequest("/api/v1/research-requests"),
  create: (payload) =>
    apiRequest("/api/v1/research-requests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
