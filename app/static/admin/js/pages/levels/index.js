import { LoadedResourcePage, base, status, sessionTypes, weekdays, toDateTimeLocal } from '../academic/shared.js';
import { api } from '../../core/api.js';
import { LevelBadge } from '../../components/level-badge.js';

export class LevelsPage extends LoadedResourcePage {
  constructor(context) {
    const config = base('Niveaux', 'Organisez les niveaux par formation.', 'Niveau', 'Ajouter un niveau', [{ key: 'program_name', label: 'Formation' }, { key: 'name', label: 'Niveau', render: (value) => new LevelBadge(value).render() }, { key: 'status', label: 'Statut', type: 'status' }], [], (r) => [{ name: 'name', label: 'Nom du niveau', value: r.name, required: true }, { name: 'status', label: 'Statut', options: status, value: r.status }]);
    super(context, '/api/admin/levels', config, async () => { const programs = await api.request('/api/admin/programs'); config.createFields = [{ name: 'program_id', label: 'Formation', options: programs.map((x) => ({ value: String(x.id), label: `${x.code} — ${x.name}` })), required: true }, { name: 'name', label: 'Nom du niveau', required: true, maxLength: 80 }]; });
  }
  async save(values, form, row) { if (!row) values.program_id = Number(values.program_id); return super.save(values, form, row); }
}
