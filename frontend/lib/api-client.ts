import axios, { AxiosInstance, InternalAxiosRequestConfig } from "axios";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

// ─── Request interceptor — attach access token ────────────────────────────────

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (typeof window !== "undefined") {
      try {
        const raw = localStorage.getItem("absa-auth");
        if (raw) {
          const state = JSON.parse(raw);
          const token = state?.state?.accessToken;
          if (token && config.headers) {
            config.headers.Authorization = `Bearer ${token}`;
          }
        }
      } catch {
        // ignore parse errors
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ─── Response interceptor — token refresh on 401 ─────────────────────────────

let isRefreshing = false;
let failedQueue: Array<{ resolve: (v: string) => void; reject: (e: unknown) => void }> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((p) => (error ? p.reject(error) : p.resolve(token!)));
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise<string>((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            return apiClient(originalRequest);
          })
          .catch((e) => Promise.reject(e));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const raw = localStorage.getItem("absa-auth");
        const state = raw ? JSON.parse(raw) : null;
        const refreshToken = state?.state?.refreshToken;

        if (!refreshToken) throw new Error("No refresh token");

        const res = await axios.post(`${BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        });

        const { access_token, refresh_token } = res.data;

        // Update persisted store
        if (state) {
          state.state.accessToken = access_token;
          state.state.refreshToken = refresh_token;
          localStorage.setItem("absa-auth", JSON.stringify(state));
        }

        originalRequest.headers.Authorization = `Bearer ${access_token}`;
        processQueue(null, access_token);
        return apiClient(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        localStorage.removeItem("absa-auth");
        window.location.href = "/auth/login";
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

// ─── Typed helpers ────────────────────────────────────────────────────────────

export const api = {
  // Auth
  login: (email: string, password: string) =>
    apiClient.post("/auth/login", { email, password }),
  register: (data: { full_name: string; email: string; password: string }) =>
    apiClient.post("/auth/register", data),
  me: () => apiClient.get("/auth/me"),
  refresh: (refreshToken: string) =>
    apiClient.post("/auth/refresh", { refresh_token: refreshToken }),

  // Investigations
  listInvestigations: (params?: { skip?: number; limit?: number }) =>
    apiClient.get("/investigations", { params }),
  createInvestigation: (data: { name: string; description?: string }) =>
    apiClient.post("/investigations", data),
  getInvestigation: (id: string) => apiClient.get(`/investigations/${id}`),
  updateInvestigation: (id: string, data: Partial<{ name: string; description: string }>) =>
    apiClient.patch(`/investigations/${id}`, data),
  deleteInvestigation: (id: string) => apiClient.delete(`/investigations/${id}`),

  // Upload
  uploadStatement: (investigationId: string, file: File) => {
    const form = new FormData();
    form.append("investigation_id", investigationId);
    form.append("file", file);
    return apiClient.post("/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },

  // Transactions
  listTransactions: (investigationId: string, params?: Record<string, unknown>) =>
    apiClient.get(`/investigations/${investigationId}/transactions`, { params }),

  // Graph
  getGraph: (investigationId: string) =>
    apiClient.get(`/investigations/${investigationId}/graph`),

  // Alerts
  listAlerts: (investigationId: string) =>
    apiClient.get(`/investigations/${investigationId}/alerts`),
  markAlertRead: (alertId: string) =>
    apiClient.patch(`/alerts/${alertId}/read`),

  // Reports
  generateReport: (investigationId: string) =>
    apiClient.post(`/investigations/${investigationId}/report`),
  downloadReport: (reportId: string) =>
    apiClient.get(`/reports/${reportId}/download`, { responseType: "blob" }),
};
