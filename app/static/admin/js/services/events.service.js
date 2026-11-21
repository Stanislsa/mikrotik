import { api } from '../core/api.js';
const queryString = ({ offset, limit, query, filters }) => {
  const params = new URLSearchParams({ offset: String(offset), limit: String(limit), q: query || '' });
  for (const key of ['event_type', 'result', 'user_id', 'date_from', 'date_to']) if (filters?.[key]) params.set(key, filters[key]);
  return params.toString();
};
export const eventsService = Object.freeze({ list: (options = {}) => api.request(`/api/admin/events?${queryString({ offset: options.offset ?? 0, limit: options.limit ?? 50, query: options.query ?? '', filters: options.filters || {} })}`) });
