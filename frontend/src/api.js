const API_BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });

  if (!response.ok) {
    if (response.status === 401 && path !== "/api/auth/login") {
      window.dispatchEvent(new Event("auth:expired"));
    }
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    throw new Error(Array.isArray(detail) ? detail.map((item) => item.msg).join(", ") : detail || "Request failed.");
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  dashboard: () => request("/api/dashboard"),
  adminAssets: (filters = {}) => {
    const query = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined) query.set(key, value);
    });
    const suffix = query.toString();
    return request(`/api/admin/assets${suffix ? `?${suffix}` : ""}`);
  },
  adminAsset: (id) => request(`/api/admin/assets/${id}`),
  assets: ({ category, subcategory } = {}) => {
    const query = new URLSearchParams();
    if (category) query.set("category", category);
    if (subcategory) query.set("subcategory", subcategory);
    const suffix = query.toString();
    return request(`/api/assets${suffix ? `?${suffix}` : ""}`);
  },
  departments: ({ includeInactive = false } = {}) =>
    request(`/api/departments${includeInactive ? "?include_inactive=true" : ""}`),
  createDepartment: (data) => request("/api/departments", { method: "POST", body: JSON.stringify(data) }),
  updateDepartment: (id, data) => request(`/api/departments/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivateDepartment: (id) => request(`/api/departments/${id}`, { method: "DELETE" }),
  categories: ({ departmentId, search, includeInactive = false } = {}) => {
    const query = new URLSearchParams();
    if (departmentId) query.set("department_id", departmentId);
    if (search) query.set("search", search);
    if (includeInactive) query.set("include_inactive", "true");
    const suffix = query.toString();
    return request(`/api/categories${suffix ? `?${suffix}` : ""}`);
  },
  createCategory: (data) => request("/api/categories", { method: "POST", body: JSON.stringify(data) }),
  updateCategory: (id, data) => request(`/api/categories/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivateCategory: (id) => request(`/api/categories/${id}`, { method: "DELETE" }),
  subcategories: (categoryId, { includeInactive = false } = {}) => {
    const query = new URLSearchParams({ category_id: categoryId });
    if (includeInactive) query.set("include_inactive", "true");
    return request(`/api/subcategories?${query}`);
  },
  createSubcategory: (data) => request("/api/subcategories", { method: "POST", body: JSON.stringify(data) }),
  updateSubcategory: (id, data) => request(`/api/subcategories/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivateSubcategory: (id) => request(`/api/subcategories/${id}`, { method: "DELETE" }),
  asset: (id) => request(`/api/assets/${id}`),
  createAsset: (data) => request("/api/assets", { method: "POST", body: JSON.stringify(data) }),
  updateAsset: (id, data) => request(`/api/assets/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteAsset: (id) => request(`/api/assets/${id}`, { method: "DELETE" }),
  session: () => request("/api/auth/session"),
  login: (admin_id, password) => request("/api/auth/login", { method: "POST", body: JSON.stringify({ admin_id, password }) }),
  logout: () => request("/api/auth/logout", { method: "POST" }),
};

export function assetQrUrl(id) {
  return `${API_BASE}/api/assets/${id}/qr`;
}
