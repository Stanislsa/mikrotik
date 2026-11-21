/** Central same-origin API client. Session cookies stay in the browser; CSRF is kept in memory only. */
export class ApiError extends Error {
  constructor(status, message, detail = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

export class NetworkError extends Error {
  constructor(cause, message = 'Le serveur est injoignable. Vérifiez votre connexion puis réessayez.') {
    super(message);
    this.name = 'NetworkError';
    this.cause = cause;
  }
}

export class ApiClient {
  constructor({ fetcher = window.fetch.bind(window), eventTarget = window } = {}) {
    this.fetcher = fetcher;
    this.eventTarget = eventTarget;
    this.csrfToken = null;
    this.sessionExpiryNotified = false;
  }

  resetSession() {
    this.csrfToken = null;
    this.sessionExpiryNotified = false;
  }

  async getCsrfToken() {
    if (this.csrfToken) return this.csrfToken;
    const data = await this.request('/api/auth/csrf', { method: 'GET', skipCsrf: true });
    if (!data.csrf_token) throw new Error('Le serveur n’a pas fourni de jeton de sécurité.');
    this.csrfToken = data.csrf_token;
    return this.csrfToken;
  }

  async request(path, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = new Headers(options.headers || {});
    const isReadOnly = ['GET', 'HEAD', 'OPTIONS'].includes(method);
    if (options.body != null && !headers.has('Content-Type') && !(options.body instanceof FormData)) {
      headers.set('Content-Type', 'application/json');
    }
    const isLogin = path === '/api/auth/login';
    if (!isReadOnly && !options.skipCsrf && !isLogin) {
      headers.set('X-CSRF-Token', await this.getCsrfToken());
    }

    let response;
    const controller = new AbortController();
    const timeoutMs = options.timeoutMs ?? 15000;
    const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
    try {
      response = await this.fetcher(path, {
        ...options,
        method,
        headers,
        signal: options.signal || controller.signal,
        credentials: 'same-origin',
      });
    } catch (error) {
      if (controller.signal.aborted && !options.signal?.aborted) {
        throw new NetworkError(error, 'Le serveur met trop de temps à répondre. Vérifiez la connexion puis réessayez.');
      }
      throw new NetworkError(error);
    } finally {
      window.clearTimeout(timeout);
    }

    const data = await this.parseResponse(response);
    if (!response.ok) {
      if (response.status === 401 && !isLogin) this.notifySessionExpired();
      throw this.createHttpError(response.status, data, { isLogin });
    }
    if (path === '/api/auth/me') this.sessionExpiryNotified = false;
    return data;
  }

  async parseResponse(response) {
    if (response.status === 204) return null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) return response.json().catch(() => ({}));
    const text = await response.text().catch(() => '');
    return text ? { detail: text } : {};
  }

  createHttpError(status, data, { isLogin = false } = {}) {
    const detail = data?.detail ?? data?.message ?? null;
    const supplied = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map((item) => item.msg).filter(Boolean).join(' · ') : null;
    const messages = {
      401: isLogin ? supplied || 'Identifiants invalides.' : 'Votre session est absente ou a expiré. Reconnectez-vous pour continuer.',
      403: supplied ? `Accès interdit : ${supplied}` : 'Accès interdit : votre compte ne dispose pas des droits nécessaires.',
      404: supplied || 'Cette ressource est introuvable.',
      409: supplied || 'Cette opération entre en conflit avec les données existantes.',
      500: 'Le serveur a rencontré une erreur. Réessayez plus tard.',
    };
    return new ApiError(status, messages[status] || supplied || `La demande a échoué (HTTP ${status}).`, detail);
  }

  notifySessionExpired() {
    if (this.sessionExpiryNotified) return;
    this.sessionExpiryNotified = true;
    this.eventTarget.dispatchEvent(new CustomEvent('admin:session-expired'));
  }
}

export const api = new ApiClient();
