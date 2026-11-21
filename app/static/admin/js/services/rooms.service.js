import { ResourceService } from './resource.service.js';
export const roomsService = new ResourceService({ path: '/api/admin/rooms', listQuery: ({ offset, limit }) => `?skip=${offset}&limit=${limit}` });
