import { ResourceService } from './resource.service.js';
export const usersService = new ResourceService({ path: '/api/admin/users', listQuery: ({ offset, limit, query }) => `?offset=${offset}&limit=${limit}${query ? `&q=${encodeURIComponent(query)}` : ''}` });
