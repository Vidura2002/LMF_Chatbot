/**
 * Centralized Axios API client with JWT injection and error handling.
 */
import axios, { AxiosError } from 'axios';
import type {
  ChatResponse, SendMessageRequest, InventoryItem,
  ExpiryRecord, Warehouse, DashboardStats,
} from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:3001';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
});

// Inject JWT from localStorage on every request
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('lmf_access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Redirect to login on 401
apiClient.interceptors.response.use(
  (res) => res,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('lmf_access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  },
);

// ── Auth ──────────────────────────────────────────────────
export const authApi = {
  login: (email: string, password: string) =>
    apiClient.post<{ accessToken: string; user: any }>('/api/auth/login', { email, password }),
  getProfile: () => apiClient.get('/api/auth/profile'),
};

// ── Chat ──────────────────────────────────────────────────
export const chatApi = {
  sendMessage: (data: SendMessageRequest) =>
    apiClient.post<ChatResponse>('/api/chat/message', data),
  clearSession: (sessionId: string) =>
    apiClient.delete(`/api/chat/sessions/${sessionId}`),
};

// ── Inventory ─────────────────────────────────────────────
export const inventoryApi = {
  getList: (warehouseId?: string) =>
    apiClient.get<InventoryItem[]>('/api/inventory', {
      params: warehouseId ? { warehouseId } : {},
    }),
  getLowStock: (warehouseId?: string) =>
    apiClient.get<InventoryItem[]>('/api/inventory/low-stock', {
      params: warehouseId ? { warehouseId } : {},
    }),
  getExpiryAlerts: (days = 30, warehouseId?: string) =>
    apiClient.get<ExpiryRecord[]>('/api/inventory/expiry-alerts', {
      params: { days, ...(warehouseId ? { warehouseId } : {}) },
    }),
  getWarehouses: () => apiClient.get<Warehouse[]>('/api/inventory/warehouses'),
  getDashboard: (warehouseId?: string) =>
    apiClient.get<DashboardStats>('/api/inventory/dashboard', {
      params: warehouseId ? { warehouseId } : {},
    }),
};
