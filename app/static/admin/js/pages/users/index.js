import { ResourcePage } from '../shared/resource-page.js';
import { usersService } from '../../services/users.service.js';
import { api } from '../../core/api.js';

const roleOptions = [{ value: 'user', label: 'Utilisateur' }, { value: 'admin', label: 'Administrateur' }, { value: 'schedule_manager', label: 'Gestionnaire des horaires' }];
const typeOptions = [{ value: 'student', label: 'Étudiant' }, { value: 'staff', label: 'Personnel' }];
const statusOptions = [{ value: 'active', label: 'Actif' }, { value: 'disabled', label: 'Désactivé' }];

export class UsersPage extends ResourcePage {
  constructor({ root, notify }) {
    super({ root, service: usersService, notify, config: { pageId: 'users',
      title: 'Utilisateurs', description: 'Consultez les comptes, gérez leur statut et réinitialisez leurs mots de passe.', createLabel: 'Créer un utilisateur', listLabel: 'Comptes utilisateurs', itemName: 'Compte', itemLabel: 'comptes', searchLabel: 'Rechercher un matricule', emptyTitle: 'Aucun utilisateur trouvé', emptyDescription: 'La liste ne contient aucun résultat pour ce matricule.', actions: [
        { label: () => 'Modifier', run: (row, page) => page.openForm(row) },
        { label: (row) => row.status === 'active' ? 'Désactiver' : 'Activer', run: (row, page) => page.deactivate(row, row.status === 'active' ? 'disabled' : 'active') },
        { label: () => 'Réinitialiser le mot de passe', run: (row, page) => page.resetPassword(row) },
      ],
      filters: [
        { key: 'user_type', label: 'Filtrer par type', options: [{ value: '', label: 'Tous les types' }, { value: 'student', label: 'Étudiants' }, { value: 'staff', label: 'Personnel' }] },
        { key: 'status', label: 'Filtrer par statut', options: [{ value: '', label: 'Tous les statuts' }, { value: 'active', label: 'Actifs' }, { value: 'disabled', label: 'Désactivés' }] },
        { key: 'roles', label: 'Filtrer par rôle', value: (row) => row.roles, options: [{ value: '', label: 'Tous les rôles' }, { value: 'user', label: 'Utilisateur' }, { value: 'admin', label: 'Administrateur' }, { value: 'schedule_manager', label: 'Gestionnaire des horaires' }] },
      ],
      note: 'Les filtres s’appliquent aux résultats chargés; la recherche serveur porte sur le matricule.',
      columns: [{ key: 'matricule', label: 'Matricule' }, { key: 'first_name', label: 'Prénom' }, { key: 'last_name', label: 'Nom' }, { key: 'user_type', label: 'Type' }, { key: 'group_id', label: 'Groupe' }, { key: 'roles', label: 'Rôles', format: (roles) => roles?.join(', ') || '—' }, { key: 'status', label: 'Statut', type: 'status' }],
      createFields: [{ name: 'matricule', label: 'Matricule', required: true, maxLength: 80 }, { name: 'password', label: 'Mot de passe (12 caractères minimum)', type: 'password', required: true, minLength: 12, autocomplete: 'new-password' }, { name: 'first_name', label: 'Prénom', maxLength: 100 }, { name: 'last_name', label: 'Nom', maxLength: 100 }, { name: 'user_type', label: 'Type de compte', options: typeOptions, value: 'student' }, { name: 'group_id', label: 'ID du groupe (facultatif)', type: 'number', min: 1 }, { name: 'role', label: 'Rôle', options: roleOptions, value: 'user' }],
      editFields: (row) => [{ name: 'first_name', label: 'Prénom', value: row.first_name, maxLength: 100 }, { name: 'last_name', label: 'Nom', value: row.last_name, maxLength: 100 }, { name: 'user_type', label: 'Type de compte', options: typeOptions, value: row.user_type }, { name: 'group_id', label: 'ID du groupe (facultatif)', type: 'number', min: 1, value: row.group_id ?? '' }, { name: 'role', label: 'Rôle', options: roleOptions, value: row.roles?.[0] || 'user' }, { name: 'status', label: 'Statut', options: statusOptions, value: row.status }],
      serialize: (values, row) => {
        const payload = Object.fromEntries(Object.entries(values).filter(([key, value]) => key === 'group_id' || value !== ''));
        if ('group_id' in values) payload.group_id = values.group_id ? Number(values.group_id) : null;
        if (row) delete payload.password;
        return payload;
      }, describe: (row) => row.matricule,
    } });
  }

  async render() {
    const groups = await api.request('/api/admin/groups');
    const options = [{ value: '', label: 'Aucun groupe' }, ...groups.map((group) => ({ value: String(group.id), label: `${group.program_name} · ${group.level_name} · ${group.name} (${group.academic_year || 'sans année'})` }))];
    this.config.createFields.find((field) => field.name === 'group_id').options = options;
    this.config.editFields = (row) => [
      { name: 'first_name', label: 'Prénom', value: row.first_name, maxLength: 100 },
      { name: 'last_name', label: 'Nom', value: row.last_name, maxLength: 100 },
      { name: 'user_type', label: 'Type de compte', options: typeOptions, value: row.user_type },
      { name: 'group_id', label: 'Groupe', options, value: row.group_id ? String(row.group_id) : '' },
      { name: 'role', label: 'Rôle', options: roleOptions, value: row.roles?.[0] || 'user' },
      { name: 'status', label: 'Statut', options: statusOptions, value: row.status },
    ];
    await super.render();
  }
}
