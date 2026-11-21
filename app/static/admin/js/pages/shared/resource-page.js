import { DataTable } from '../../components/table.js';
import { FormBuilder } from '../../components/form.js';
import { Modal } from '../../components/modal.js';
import { confirmAction } from '../../components/confirmation.js';
import { createSearch } from '../../components/search.js';
import { loader } from '../../components/loader.js';
import { Pagination } from '../../components/pagination.js';
import { TemplateLoader } from '../../core/template-loader.js';

/** Generic CRUD page limited to operations and fields exposed by its backend service. */
export class ResourcePage {
  constructor({ root, service, config, notify }) {
    this.root = root; this.service = service; this.config = config; this.notify = notify;
    this.offset = 0; this.limit = 50; this.query = ''; this.rows = []; this.total = null; this.loading = false; this.requestId = 0;
    this.filterValues = {};
  }

  async render() {
    const pageId = this.config.pageId || 'resource';
    TemplateLoader.attachPageStyles(pageId);
    const fragment = await TemplateLoader.load('/static/admin/templates/pages/' + pageId + '.html');
    fragment.querySelector('.resource-page').dataset.page = pageId;
    const setText = (selector, value) => { fragment.querySelector(selector).textContent = value; };
    setText('[data-slot="title"]', this.config.title);
    setText('[data-slot="description"]', this.config.description);
    setText('[data-slot="list-title"]', this.config.listLabel);
    const create = fragment.querySelector('[data-action="create"]');
    create.textContent = `+ ${this.config.createLabel}`;
    create.addEventListener('click', () => this.openForm());
    fragment.querySelector('[data-action="refresh"]').addEventListener('click', () => this.load());
    const search = createSearch({ label: this.config.searchLabel, placeholder: this.config.searchLabel, value: this.query, onInput: (value) => this.search(value) });
    fragment.querySelector('[data-slot="search"]').replaceChildren(search);
    const filters = fragment.querySelector('[data-slot="filters"]');
    for (const filter of this.config.filters || []) {
      const select = TemplateLoader.fragment('filter-select').querySelector('select'); select.setAttribute('aria-label', filter.label);
      for (const option of filter.options) { const node = TemplateLoader.fragment('option').querySelector('option'); node.value = option.value; node.textContent = option.label; select.append(node); }
      select.addEventListener('change', () => { this.filterValues[filter.key] = select.value; this.renderTable(); });
      filters.append(select);
    }
    if (this.config.note) { const note = fragment.querySelector('[data-slot="note"]'); note.textContent = this.config.note; note.hidden = false; }
    this.tableRegion = fragment.querySelector('[data-slot="table"]');
    this.pagerRegion = fragment.querySelector('[data-slot="pagination"]');
    this.root.replaceChildren(fragment);
    await this.load();
  }
  async load() {
    const requestId = ++this.requestId;
    this.loading = true; this.tableRegion.replaceChildren(loader.render(`Chargement ${this.config.listLabel.toLocaleLowerCase('fr')}…`));
    try {
      const response = await this.service.list({ offset: this.offset, limit: this.limit, query: this.query });
      if (requestId !== this.requestId) return;
      if (this.config.envelope) {
        this.rows = response.items || []; this.total = response.total;
      } else {
        this.rows = Array.isArray(response) ? response : []; this.total = null;
      }
      this.renderTable();
    } catch (error) {
      if (requestId !== this.requestId) return;
      const empty = loader.empty('Erreur de chargement', error.message); empty.classList.add('error-panel');
      const retry = TemplateLoader.fragment('action-button').querySelector('button'); retry.className = 'button-secondary'; retry.textContent = 'Réessayer'; retry.addEventListener('click', () => this.load()); empty.append(retry);
      this.tableRegion.replaceChildren(empty);
    } finally { if (requestId === this.requestId) this.loading = false; }
  }

  renderTable() {
    let rows = this.rows;
    if (this.config.clientSearch && this.query) {
      const query = this.query.toLocaleLowerCase('fr');
      rows = rows.filter((row) => this.config.searchKeys.some((key) => String(row[key] ?? '').toLocaleLowerCase('fr').includes(query)));
    }
    if (this.config.filters) rows = rows.filter((row) => this.config.filters.every((filter) => {
      const selected = this.filterValues[filter.key];
      if (!selected) return true;
      const value = filter.value ? filter.value(row) : row[filter.key];
      return Array.isArray(value) ? value.includes(selected) : String(value ?? '') === selected;
    }));
    const columns = [...this.config.columns];
    if (this.config.actions) columns.push({ key: '__actions', label: 'Actions', render: (_value, row) => this.renderActions(row) });
    const table = new DataTable({ columns, rows, emptyTitle: this.config.emptyTitle, emptyDescription: this.config.emptyDescription }).render();
    this.tableRegion.replaceChildren(table);
    this.pagerRegion.replaceChildren();
    if (this.config.envelope && this.total != null) {
      const pagination = new Pagination({ limit: this.limit, onChange: ({ offset }) => { this.offset = offset; this.load(); } });
      pagination.offset = this.offset;
      this.pagerRegion.append(pagination.render({ total: this.total, label: this.config.itemLabel }));
    } else if (!this.config.envelope && !this.config.clientSearch && (this.offset > 0 || this.rows.length === this.limit)) {
      const nav = TemplateLoader.fragment('pagination').querySelector('nav');
      nav.querySelector('[data-slot="summary"]').textContent = `Page ${Math.floor(this.offset / this.limit) + 1}`;
      const previous = nav.querySelector('[data-action="previous"]'); previous.disabled = this.offset === 0; previous.addEventListener('click', () => { this.offset = Math.max(0, this.offset - this.limit); this.load(); });
      const next = nav.querySelector('[data-action="next"]'); next.disabled = this.rows.length < this.limit; next.addEventListener('click', () => { this.offset += this.limit; this.load(); });
      this.pagerRegion.append(nav);
    }
  }

  renderActions(row) {
    const actions = TemplateLoader.fragment('row-actions').querySelector('.row-actions');
    for (const action of this.config.actions) {
      const button = TemplateLoader.fragment('action-button').querySelector('button');
      button.className = action.danger ? 'button-danger button-small' : 'button-secondary button-small';
      button.textContent = action.label(row); button.addEventListener('click', () => action.run(row, this)); actions.append(button);
    }
    return actions;
  }
  async search(value) {
    this.query = value.trim(); this.offset = 0;
    if (this.config.clientSearch) { this.renderTable(); return; }
    clearTimeout(this.searchTimer); this.searchTimer = setTimeout(() => this.load(), 250);
  }

  openForm(row = null) {
    const fields = row ? this.config.editFields(row) : this.config.createFields;
    const form = new FormBuilder({ fields, submitLabel: row ? 'Enregistrer les modifications' : this.config.createLabel, onSubmit: (values, nativeForm) => this.save(values, nativeForm, row) }).render();
    const cancel = TemplateLoader.fragment('action-button').querySelector('button'); cancel.className = 'button-secondary'; cancel.textContent = 'Fermer';
    const modal = new Modal({ title: row ? `Modifier · ${this.config.itemName}` : this.config.createLabel, content: form, actions: [cancel] });
    cancel.addEventListener('click', () => modal.close());
    modal.open();
  }

  async save(values, form, row) {
    const submit = form.querySelector('button[type="submit"]'); submit.disabled = true;
    try {
      const payload = this.config.serialize(values, row);
      if (row) await this.service.update(row.id, payload); else await this.service.create(payload);
      this.notify(`${this.config.itemName} ${row ? 'modifié' : 'créé'}.`, 'success');
      form.closest('dialog')?.close(); this.offset = 0; await this.load();
    } catch (error) {
      this.notify(error.message, 'error', 0); submit.disabled = false;
    }
  }

  async deactivate(row, status, field = 'status') {
    try {
      await this.service.update(row.id, { [field]: status });
      this.notify(`${this.config.itemName} mis à jour.`, 'success'); await this.load();
    } catch (error) { this.notify(error.message, 'error', 0); }
  }

  async remove(row) {
    const confirmed = await confirmAction(`Supprimer ${this.config.itemName} « ${this.config.describe(row)} » ? Cette action est définitive.`, { confirmLabel: 'Supprimer' });
    if (!confirmed) return;
    try { await this.service.remove(row.id); this.notify(`${this.config.itemName} supprimé.`, 'success'); await this.load(); }
    catch (error) { this.notify(error.message, 'error', 0); }
  }

  async resetPassword(row) {
    const form = new FormBuilder({ fields: [{ name: 'password', label: 'Nouveau mot de passe (12 caractères minimum)', type: 'password', required: true, minLength: 12, autocomplete: 'new-password' }], submitLabel: 'Réinitialiser', onSubmit: async (values, nativeForm) => {
      const button = nativeForm.querySelector('button[type="submit"]'); button.disabled = true;
      try { await this.service.resetPassword(row.id, values.password); this.notify('Mot de passe réinitialisé.', 'success'); nativeForm.closest('dialog')?.close(); }
      catch (error) { this.notify(error.message, 'error', 0); button.disabled = false; }
    } }).render();
    const cancel = TemplateLoader.fragment('action-button').querySelector('button'); cancel.className = 'button-secondary'; cancel.textContent = 'Annuler';
    const modal = new Modal({ title: `Réinitialiser · ${row.matricule}`, content: form, actions: [cancel] });
    cancel.addEventListener('click', () => modal.close()); modal.open();
  }
}
