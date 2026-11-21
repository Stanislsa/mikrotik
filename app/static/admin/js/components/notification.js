import { TemplateLoader } from '../core/template-loader.js';

/** Accessible toast notifications use the external HTML template. */
export class NotificationCenter {
  constructor(region) { this.region = region; }
  show(message, type = 'info', duration = 5000) {
    const toast = TemplateLoader.fragment('toast').querySelector('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', type === 'error' ? 'alert' : 'status');
    toast.querySelector('[data-slot="message"]').textContent = message;
    toast.querySelector('.toast-close').addEventListener('click', () => toast.remove());
    this.region.replaceChildren(toast);
    if (duration > 0) window.setTimeout(() => toast.remove(), duration);
  }
}
