import { TemplateLoader } from '../core/template-loader.js';

/** Contrôle de pagination basé sur le modèle HTML partagé. */
export class Pagination {
  constructor({ limit = 50, onChange } = {}) { this.limit = limit; this.offset = 0; this.onChange = onChange; }
  setOffset(offset) { this.offset = Math.max(0, offset); this.onChange?.({ limit: this.limit, offset: this.offset }); }

  render({ total, label = 'éléments' }) {
    const nav = TemplateLoader.fragment('pagination').querySelector('nav');
    const start = total === 0 ? 0 : this.offset + 1;
    const end = Math.min(this.offset + this.limit, total);
    nav.setAttribute('aria-label', 'Pagination');
    nav.querySelector('[data-slot="summary"]').textContent = `${start}–${end} sur ${total} ${label}`;
    const previous = nav.querySelector('[data-action="previous"]');
    previous.disabled = this.offset === 0;
    previous.addEventListener('click', () => this.setOffset(this.offset - this.limit));
    const next = nav.querySelector('[data-action="next"]');
    next.disabled = this.offset + this.limit >= total;
    next.addEventListener('click', () => this.setOffset(this.offset + this.limit));
    return nav;
  }
}
