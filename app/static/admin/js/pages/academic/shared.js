import { ResourcePage } from '../shared/resource-page.js';
import { ResourceService } from '../../services/resource.service.js';
import { api } from '../../core/api.js';

export const status = [{ value: 'active', label: 'Actif' }, { value: 'disabled', label: 'Désactivé' }];
export const sessionTypes = [{ value: 'course', label: 'Cours' }, { value: 'tp', label: 'TP' }];
export const weekdays = [{ value: '0', label: 'Lundi' }, { value: '1', label: 'Mardi' }, { value: '2', label: 'Mercredi' }, { value: '3', label: 'Jeudi' }, { value: '4', label: 'Vendredi' }, { value: '5', label: 'Samedi' }, { value: '6', label: 'Dimanche' }];
const service = (path) => new ResourceService({ path });
export const toDateTimeLocal = (value) => {
  const date = new Date(value);
  if (Number.isNaN(date.valueOf())) return '';
  const local = new Date(date.valueOf() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
};
export const base = (title, description, itemName, createLabel, columns, createFields, editFields, serialize = (values) => values) => ({
  title, description, itemName, createLabel, pageId: ({ 'Programmes': 'programs', 'Niveaux': 'levels', 'Groupes': 'groups', 'Cours': 'courses', 'Emploi du temps': 'timetable', 'Exceptions d’accès': 'exceptions' })[title], listLabel: title, itemLabel: title.toLocaleLowerCase('fr'), searchLabel: `Rechercher ${title.toLocaleLowerCase('fr')}`,
  emptyTitle: `Aucun élément`, emptyDescription: `Aucune donnée ${title.toLocaleLowerCase('fr')} enregistrée.`, clientSearch: true,
  columns, searchKeys: columns.map((column) => column.key), createFields, editFields, serialize, describe: (row) => row.name || row.code || `#${row.id}`,
  actions: [{ label: () => 'Modifier', run: (row, page) => page.openForm(row) }, { label: (row) => row.status === 'active' ? 'Désactiver' : 'Activer', run: (row, page) => page.deactivate(row, row.status === 'active' ? 'disabled' : 'active') }],
});

export class LoadedResourcePage extends ResourcePage {
  constructor(context, path, config, loadReferences = async () => {}) { super({ ...context, service: service(path), config }); this.loadReferences = loadReferences; }
  async render() { await this.loadReferences(); await super.render(); }
}

