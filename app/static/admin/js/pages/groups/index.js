import { LoadedResourcePage, base, status, sessionTypes, weekdays, toDateTimeLocal } from '../academic/shared.js';
import { api } from '../../core/api.js';
import { LevelBadge } from '../../components/level-badge.js';

export class GroupsPage extends LoadedResourcePage {
  constructor(context) {
    const config = base('Groupes', 'Associez les groupes à un niveau et à une année académique.', 'Groupe', 'Ajouter un groupe', [{ key: 'program_name', label: 'Formation' }, { key: 'level_name', label: 'Niveau', render: (value) => new LevelBadge(value).render() }, { key: 'name', label: 'Groupe' }, { key: 'academic_year', label: 'Année académique' }, { key: 'status', label: 'Statut', type: 'status' }], [], (r) => [{ name: 'name', label: 'Nom', value: r.name, required: true }, { name: 'academic_year', label: 'Année académique', value: r.academic_year }, { name: 'status', label: 'Statut', options: status, value: r.status }]);
    super(context, '/api/admin/groups', config, async () => { const levels = await api.request('/api/admin/levels'); config.createFields = [{ name: 'level_id', label: 'Niveau', options: levels.map((x) => ({ value: String(x.id), label: `${x.program_name} · ${x.name}` })), required: true }, { name: 'name', label: 'Nom du groupe', required: true, maxLength: 100 }, { name: 'academic_year', label: 'Année académique', maxLength: 20 }]; });
  }
  async save(values, form, row) { if (!row) values.level_id = Number(values.level_id); return super.save(values, form, row); }
}
