import { api } from '../core/api.js';

/** Small service for domains whose list and CRUD endpoints are actually available. */
export class ResourceService {
  constructor({ path, listQuery = () => '' } = {}) {
    this.path = path;
    this.listQuery = listQuery;
  }

  async list({ offset = 0, limit = 50, query = '' } = {}) {
    const suffix = this.listQuery({ offset, limit, query });
    return api.request(`${this.path}${suffix}`);
  }

  async create(values) { return api.request(this.path, { method: 'POST', body: JSON.stringify(values) }); }
  async update(id, values) { return api.request(`${this.path}/${id}`, { method: 'PATCH', body: JSON.stringify(values) }); }
  async remove(id) { return api.request(`${this.path}/${id}`, { method: 'DELETE' }); }
  async resetPassword(id, password) { return api.request(`${this.path}/${id}/reset-password`, { method: 'POST', body: JSON.stringify({ password }) }); }
}
