import { api } from '../core/api.js';
export const dashboardService = Object.freeze({ get: () => api.request('/api/admin/dashboard') });
