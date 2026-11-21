import { LoadedResourcePage, base, status, sessionTypes, weekdays, toDateTimeLocal } from '../academic/shared.js';
import { api } from '../../core/api.js';

export class ProgramsPage extends LoadedResourcePage {
  constructor(context) { super(context, '/api/admin/programs', base('Programmes', 'Gérez les formations universitaires.', 'Programme', 'Ajouter une formation', [{ key: 'code', label: 'Code' }, { key: 'name', label: 'Formation' }, { key: 'status', label: 'Statut', type: 'status' }], [{ name: 'code', label: 'Code', required: true, maxLength: 40 }, { name: 'name', label: 'Nom', required: true, maxLength: 160 }], (r) => [{ name: 'name', label: 'Nom', value: r.name, required: true }, { name: 'status', label: 'Statut', options: status, value: r.status }])); }
}
