import { ResourcePage } from '../shared/resource-page.js';
import { teachersService } from '../../services/teachers.service.js';

const statusOptions = [{ value: 'active', label: 'Actif' }, { value: 'inactive', label: 'Inactif' }];
export class TeachersPage extends ResourcePage {
  constructor({ root, notify }) {
    super({ root, service: teachersService, notify, config: { pageId: 'teachers',
      title: 'Enseignants', description: 'Gérez le référentiel des enseignants et leur disponibilité.', createLabel: 'Ajouter un enseignant', listLabel: 'Enseignants référencés', itemName: 'Enseignant', itemLabel: 'enseignants', searchLabel: 'Rechercher par matricule', emptyTitle: 'Aucun enseignant trouvé', emptyDescription: 'L’API de recherche filtre les enseignants par matricule.', actions: [
        { label: () => 'Modifier', run: (row, page) => page.openForm(row) },
        { label: (row) => row.status === 'active' ? 'Désactiver' : 'Activer', run: (row, page) => page.deactivate(row, row.status === 'active' ? 'inactive' : 'active') },
        { label: () => 'Supprimer', danger: true, run: (row, page) => page.remove(row) },
      ],
      columns: [{ key: 'matricule', label: 'Matricule' }, { key: 'first_name', label: 'Prénom' }, { key: 'last_name', label: 'Nom' }, { key: 'email', label: 'Courriel' }, { key: 'status', label: 'Statut', type: 'status' }],
      createFields: [{ name: 'matricule', label: 'Matricule', required: true, maxLength: 80 }, { name: 'first_name', label: 'Prénom', required: true, maxLength: 100 }, { name: 'last_name', label: 'Nom', required: true, maxLength: 100 }, { name: 'email', label: 'Courriel', type: 'email', required: true, maxLength: 160 }],
      editFields: (row) => [{ name: 'first_name', label: 'Prénom', value: row.first_name, maxLength: 100 }, { name: 'last_name', label: 'Nom', value: row.last_name, maxLength: 100 }, { name: 'email', label: 'Courriel', type: 'email', value: row.email, maxLength: 160 }, { name: 'status', label: 'Statut', options: statusOptions, value: row.status }],
      serialize: (values) => Object.fromEntries(Object.entries(values).filter(([, value]) => value !== '')), describe: (row) => row.matricule,
    } });
  }
}
