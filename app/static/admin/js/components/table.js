import { TemplateLoader } from '../core/template-loader.js';
import { createStatusBadge } from './badge.js';
import { loader } from './loader.js';

/** Rend des données dans la structure HTML définie par templates/components.html. */
export class DataTable {
  constructor({ columns, rows = [], emptyTitle = 'Aucun résultat', emptyDescription = '', loading = false }) {
    Object.assign(this, { columns, rows, emptyTitle, emptyDescription, loading });
  }

  render() {
    const wrapper = TemplateLoader.fragment('table-wrapper').querySelector('.table-scroll');
    if (this.loading) { wrapper.append(loader.render()); return wrapper; }
    if (!this.rows.length) { wrapper.append(loader.empty(this.emptyTitle, this.emptyDescription)); return wrapper; }
    const heading = wrapper.querySelector('[data-slot="head"]');
    const body = wrapper.querySelector('[data-slot="body"]');
    for (const column of this.columns) {
      const th = TemplateLoader.fragment('table-heading').querySelector('th');
      th.textContent = column.label; heading.append(th);
    }
    for (const row of this.rows) {
      const tr = TemplateLoader.fragment('table-row').querySelector('tr');
      for (const column of this.columns) {
        const td = TemplateLoader.fragment('table-cell').querySelector('td');
        const value = row[column.key];
        if (column.render) td.append(column.render(value, row));
        else if (column.type === 'status') td.append(createStatusBadge(value));
        else if (column.format) td.textContent = column.format(value, row);
        else td.textContent = Array.isArray(value) ? value.join(', ') : value == null || value === '' ? '—' : String(value);
        tr.append(td);
      }
      body.append(tr);
    }
    return wrapper;
  }
}
