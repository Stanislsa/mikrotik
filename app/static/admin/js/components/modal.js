import { TemplateLoader } from '../core/template-loader.js';

/** Small native dialog wrapper that uses the external modal template. */
export class Modal {
  constructor({ title, content, actions = [] }) {
    const fragment = TemplateLoader.fragment('modal');
    this.dialog = fragment.querySelector('dialog');
    this.dialog.querySelector('[data-slot="title"]').textContent = title;
    this.dialog.querySelector('[data-slot="content"]').replaceWith(content);
    const footer = this.dialog.querySelector('[data-slot="actions"]');
    if (actions.length) footer.append(...actions); else footer.remove();
    document.body.append(this.dialog);
    this.dialog.addEventListener('close', () => this.dialog.remove(), { once: true });
  }
  open() { this.dialog.showModal(); }
  close() { this.dialog.close(); }
}
