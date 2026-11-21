import { LoadedResourcePage, base, status, sessionTypes, weekdays, toDateTimeLocal } from '../academic/shared.js';
import { api } from '../../core/api.js';

export class CoursesPage extends LoadedResourcePage {
  constructor(context) {
    const config = base('Cours', 'Gérez le catalogue des cours et travaux pratiques.', 'Cours', 'Ajouter un cours', [{ key: 'code', label: 'Code' }, { key: 'name', label: 'Intitulé' }, { key: 'session_type', label: 'Type' }, { key: 'teacher_name', label: 'Enseignant' }, { key: 'status', label: 'Statut', type: 'status' }], [], (r) => [{ name: 'name', label: 'Intitulé', value: r.name, required: true }, { name: 'session_type', label: 'Type de séance', options: sessionTypes, value: r.session_type }, { name: 'teacher_id', label: 'Enseignant (facultatif)', options: [{ value: '', label: 'Aucun enseignant' }, ...(this.teacherOptions || [])], value: r.teacher_id ? String(r.teacher_id) : '' }, { name: 'status', label: 'Statut', options: status, value: r.status }], (v) => ({ ...v, teacher_id: v.teacher_id ? Number(v.teacher_id) : null }));
    super(context, '/api/admin/courses', config, async () => { const teachers = await api.request('/api/admin/teachers?limit=200'); this.teacherOptions = teachers.map((x) => ({ value: String(x.id), label: `${x.matricule} — ${x.first_name} ${x.last_name}` })); config.createFields = [{ name: 'code', label: 'Code', required: true, maxLength: 40 }, { name: 'name', label: 'Intitulé', required: true, maxLength: 160 }, { name: 'session_type', label: 'Type de séance', options: sessionTypes, value: 'course' }, { name: 'teacher_id', label: 'Enseignant (facultatif)', options: [{ value: '', label: 'Aucun enseignant' }, ...this.teacherOptions] }]; });
  }
}
