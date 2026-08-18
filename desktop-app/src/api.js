async function request(path, options = {}) {
  const baseUrl = await window.desktop.getApiBaseUrl();
  const token = await window.desktop.getToken();

  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Token ${token}` } : {}),
      ...options.headers,
    },
  });

  if (response.status === 401) {
    await window.desktop.clearToken();
    throw new Error("SESSION_EXPIRED");
  }
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`API error ${response.status}: ${body}`);
  }
  return response.status === 204 ? null : response.json();
}

export async function login(username, password) {
  const baseUrl = await window.desktop.getApiBaseUrl();
  const response = await fetch(`${baseUrl}/api-token-auth/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) throw new Error("Invalid username or password");
  const { token } = await response.json();
  await window.desktop.saveToken(token);
  return token;
}

export async function logout() {
  await window.desktop.clearToken();
}

export const api = {
  getApplications: () => request("/api/applications/"),
  getStats: () => request("/api/applications/stats/"),
  getApplication: (id) => request(`/api/applications/${id}/`),
  updateApplicationStatus: (id, status) =>
    request(`/api/applications/${id}/`, { method: "PATCH", body: JSON.stringify({ status }) }),
  createApplication: (data) =>
    request("/api/applications/", { method: "POST", body: JSON.stringify(data) }),
  deleteApplication: (id) => request(`/api/applications/${id}/`, { method: "DELETE" }),
  getCompanies: () => request("/api/companies/"),
  createCompany: (name) => request("/api/companies/", { method: "POST", body: JSON.stringify({ name }) }),
  createInteraction: (applicationId, data) =>
    request("/api/interactions/", {
      method: "POST",
      body: JSON.stringify({ application: applicationId, ...data }),
    }),
};
