import { api } from '../core/api.js';
const sessionQuery = ({ offset, limit, query, filters }) => {
  const params = new URLSearchParams({ offset: String(offset), limit: String(limit), q: query || '' });
  for (const key of ['status', 'date_from', 'date_to']) if (filters?.[key]) params.set(key, filters[key]);
  return params.toString();
};
export const sessionsService = Object.freeze({
  list: (options = {}) => api.request(`/api/admin/sessions?${sessionQuery({ offset: options.offset ?? 0, limit: options.limit ?? 50, query: options.query ?? '', filters: options.filters || {} })}`),
  revoke: (id) => api.request(`/api/admin/sessions/${id}/revoke`, { method: 'POST' }),
});
