import { ResourcePage } from '../shared/resource-page.js';
import { roomsService } from '../../services/rooms.service.js';

const statusOptions = [{ value: 'active', label: 'Active' }, { value: 'disabled', label: 'Désactivée' }];
export class RoomsPage extends ResourcePage {
  constructor({ root, notify }) {
    super({ root, service: roomsService, notify, config: { pageId: 'rooms',
      title: 'Salles', description: 'Gérez les espaces d’enseignement et consultez leur capacité.', createLabel: 'Ajouter une salle', listLabel: 'Salles du campus', itemName: 'Salle', itemLabel: 'salles', searchLabel: 'Filtrer cette page', emptyTitle: 'Aucune salle enregistrée', emptyDescription: 'Créez une salle pour commencer le référentiel.', envelope: true, clientSearch: true, searchKeys: ['code', 'name'], actions: [
        { label: () => 'Modifier', run: (row, page) => page.openForm(row) },
        { label: (row) => row.status === 'active' ? 'Désactiver' : 'Activer', run: (row, page) => page.deactivate(row, row.status === 'active' ? 'disabled' : 'active') },
        { label: () => 'Supprimer', danger: true, run: (row, page) => page.remove(row) },
      ],
      note: 'La recherche filtre les salles de la page courante retournée par le serveur.',
      columns: [{ key: 'code', label: 'Code' }, { key: 'name', label: 'Salle' }, { key: 'capacity', label: 'Capacité', format: (value) => value == null ? 'Non renseignée' : String(value) }, { key: 'status', label: 'Statut', type: 'status' }],
      createFields: [{ name: 'code', label: 'Code de salle', required: true, maxLength: 40 }, { name: 'name', label: 'Nom', required: true, maxLength: 160 }, { name: 'capacity', label: 'Capacité (facultatif)', type: 'number', min: 1 }],
      editFields: (row) => [{ name: 'name', label: 'Nom', value: row.name, required: true, maxLength: 160 }, { name: 'capacity', label: 'Capacité (facultatif)', type: 'number', min: 1, value: row.capacity ?? '' }, { name: 'status', label: 'Statut', options: statusOptions, value: row.status }],
      serialize: (values) => ({ ...values, capacity: values.capacity ? Number(values.capacity) : null }), describe: (row) => `${row.code} — ${row.name}`,
    } });
  }
}
