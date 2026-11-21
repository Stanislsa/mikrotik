import { api } from './api.js';

/** Authentication backed by the existing secure server-side session cookie. */
export class AuthService {
  constructor(client = api) {
    this.api = client;
    this.user = null;
  }

  async getCurrentUser() {
    this.user = await this.api.request('/api/auth/me');
    return this.user;
  }

  async login(matricule, password) {
    this.api.resetSession();
    await this.api.request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ matricule, password }),
    });
    return this.getCurrentUser();
  }

  hasRole(role) {
    return Boolean(this.user?.roles?.includes(role));
  }

  canAccessAdmin() {
    return this.hasRole('admin') || this.hasRole('schedule_manager');
  }

  canAccess(requiredRoles = ['admin']) {
    return requiredRoles.some((role) => this.hasRole(role));
  }

  getRoleLabel() {
    if (this.hasRole('admin')) return 'Administrateur';
    if (this.hasRole('schedule_manager')) return 'Gestionnaire des horaires';
    return 'Utilisateur';
  }

  async logout() {
    await this.api.request('/api/auth/logout', { method: 'POST' });
    this.user = null;
    this.api.resetSession();
  }
}
