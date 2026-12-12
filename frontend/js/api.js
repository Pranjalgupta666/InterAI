/* Shared API client for the AI Interviewer frontend.
 * Talks to the FastAPI backend. Uses fetch() only - no paid SDKs. */

const API_BASE = "http://127.0.0.1:8000";

const Auth = {
  getToken() {
    return localStorage.getItem("access_token");
  },
  setToken(token) {
    localStorage.setItem("access_token", token);
  },
  clearToken() {
    localStorage.removeItem("access_token");
  },
  isLoggedIn() {
    return !!this.getToken();
  },
  requireLogin() {
    if (!this.isLoggedIn()) {
      window.location.href = "login.html";
    }
  },
  logout() {
    this.clearToken();
    window.location.href = "login.html";
  },
};

async function apiRequest(path, { method = "GET", body = null, isForm = false, auth = true } = {}) {
  const headers = {};
  if (!isForm) headers["Content-Type"] = "application/json";
  if (auth) {
    const token = Auth.getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  let resp = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    credentials: "include",
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  });

  // Try a silent refresh once if the access token expired
  if (resp.status === 401 && auth) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      headers["Authorization"] = `Bearer ${Auth.getToken()}`;
      resp = await fetch(`${API_BASE}${path}`, {
        method,
        headers,
        credentials: "include",
        body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
      });
    }
  }

  const contentType = resp.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await resp.json() : await resp.blob();

  if (!resp.ok) {
    const detail = (data && data.detail) || "Request failed";
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

async function tryRefresh() {
  try {
    const resp = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });
    if (!resp.ok) return false;
    const data = await resp.json();
    Auth.setToken(data.access_token);
    return true;
  } catch {
    return false;
  }
}

async function refreshTokenBadge() {
  const badge = document.getElementById("token-badge");
  if (!badge) return;
  try {
    const data = await apiRequest("/tokens/balance");
    badge.textContent = `${data.balance} tokens`;
  } catch {
    badge.textContent = "-- tokens";
  }
}
