import { ResourceService } from './resource.service.js';
export const teachersService = new ResourceService({ path: '/api/admin/teachers', listQuery: ({ offset, limit, query }) => `?offset=${offset}&limit=${limit}${query ? `&q=${encodeURIComponent(query)}` : ''}` });
