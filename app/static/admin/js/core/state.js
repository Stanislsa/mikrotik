/** Small observable in-memory state store; it never persists credentials or session data. */
export class AppState extends EventTarget {
  constructor() {
    super();
    this.value = { user: null, page: 'dashboard', dashboard: null };
  }

  get() {
    return { ...this.value };
  }

  update(changes) {
    this.value = { ...this.value, ...changes };
    this.dispatchEvent(new CustomEvent('change', { detail: this.get() }));
  }

  clearSession() {
    this.update({ user: null, dashboard: null });
  }
}

export const state = new AppState();
