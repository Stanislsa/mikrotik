import { DataTable } from '../../components/table.js';
import { Pagination } from '../../components/pagination.js';
import { loader } from '../../components/loader.js';
import { createSearch } from '../../components/search.js';
import { TemplateLoader } from '../../core/template-loader.js';

/** Shared paginated table for endpoints that are read-only in this backend. */
export class ReadOnlyPage {
  constructor({ root, service, title, description, columns, itemLabel, notify, filters = [], exportPath = null, pageId }) {
    Object.assign(this, { root, service, title, description, columns, itemLabel, notify, filters, exportPath, pageId });
    this.offset = 0; this.limit = 50; this.filterValues = {};
  }

  async render() {
    TemplateLoader.attachPageStyles(this.pageId);
    const fragment = await TemplateLoader.load('/static/admin/templates/pages/' + this.pageId + '.html');
    fragment.querySelector('section').dataset.page = this.pageId;
    fragment.querySelector('[data-slot="title"]').textContent = this.title;
    fragment.querySelector('[data-slot="description"]').textContent = this.description;
    this.query = '';
    this.search = createSearch({ label: `Rechercher dans ${this.itemLabel}`, placeholder: `Rechercher dans ${this.itemLabel}`, onInput: (value) => { this.query = value.trim(); this.offset = 0; clearTimeout(this.searchTimer); this.searchTimer = setTimeout(() => this.load(), 250); } });
    const tools = fragment.querySelector('[data-slot="tools"]');
    tools.append(this.search);
    if (this.exportPath) {
      const exportButton = TemplateLoader.fragment('action-button').querySelector('button'); exportButton.className = 'button-secondary'; exportButton.textContent = 'Exporter CSV';
      exportButton.addEventListener('click', () => this.exportData()); tools.append(exportButton);
    }
    const refresh = TemplateLoader.fragment('action-button').querySelector('button'); refresh.className = 'button-secondary'; refresh.textContent = 'Actualiser'; refresh.addEventListener('click', () => this.load()); tools.append(refresh);
    for (const filter of this.filters) {
      const control = filter.options ? TemplateLoader.fragment('filter-select').querySelector('select') : TemplateLoader.fragment('filter-input').querySelector('input'); control.setAttribute('aria-label', filter.label);
      if (filter.options) {
        for (const option of filter.options) { const item = TemplateLoader.fragment('option').querySelector('option'); item.value = option.value; item.textContent = option.label; control.append(item); }
      } else { control.type = filter.type || 'text'; control.placeholder = filter.label; }
      control.addEventListener('change', () => { this.filterValues[filter.key] = control.value; this.offset = 0; this.load(); });
      if (!filter.options) control.addEventListener('input', () => { this.filterValues[filter.key] = control.value; this.offset = 0; clearTimeout(this.searchTimer); this.searchTimer = setTimeout(() => this.load(), 250); });
      tools.append(control);
    }
    this.region = fragment.querySelector('[data-slot="content"]');
    this.root.replaceChildren(fragment);
    await this.load();
  }
  async load() {
    this.region.replaceChildren(loader.render(`Chargement ${this.itemLabel}…`));
    try {
      const rows = await this.service.list({ offset: this.offset, limit: this.limit, query: this.query, filters: this.filterValues });
      const table = new DataTable({ columns: this.columns, rows, emptyTitle: `Aucun ${this.itemLabel} trouvé`, emptyDescription: 'Aucun enregistrement n’a été retourné par le serveur.' }).render();
      const panel = TemplateLoader.fragment('table-panel').querySelector('.data-panel'); panel.append(table);
      const parts = [panel];
      if (rows.length === this.limit || this.offset > 0) {
        const nav = TemplateLoader.fragment('pagination').querySelector('nav'); nav.setAttribute('aria-label', `Pagination ${this.itemLabel}`);
        nav.querySelector('[data-slot="summary"]').textContent = `Page ${Math.floor(this.offset / this.limit) + 1}`;
        const previous = nav.querySelector('[data-action="previous"]'); previous.disabled = this.offset === 0; previous.addEventListener('click', () => { this.offset = Math.max(0, this.offset - this.limit); this.load(); });
        const next = nav.querySelector('[data-action="next"]'); next.disabled = rows.length < this.limit; next.addEventListener('click', () => { this.offset += this.limit; this.load(); });
        parts.push(nav);
      }
      this.region.replaceChildren(...parts);
    } catch (error) {
      const empty = loader.empty('Impossible de charger les données', error.message); empty.classList.add('panel', 'error-panel');
      const retry = TemplateLoader.fragment('action-button').querySelector('button'); retry.className = 'button-secondary'; retry.textContent = 'Réessayer'; retry.addEventListener('click', () => this.load()); empty.append(retry); this.region.replaceChildren(empty);
    }
  }

  exportData() {
    const params = new URLSearchParams({ q: this.query || '' });
    for (const [key, value] of Object.entries(this.filterValues)) if (value) params.set(key, value);
    window.location.assign(`${this.exportPath}?${params.toString()}`);
  }
}
