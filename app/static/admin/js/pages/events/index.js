import { ReadOnlyPage } from '../shared/read-only-page.js';
import { eventsService } from '../../services/events.service.js';

export class EventsPage extends ReadOnlyPage {
  constructor({ root, notify }) {
    super({ root, service: eventsService, notify, pageId: 'events', title: 'Journal des événements', description: 'Historique filtrable en lecture seule des événements d’accès et de sécurité.', itemLabel: 'événements', exportPath: '/api/admin/events/export.csv', filters: [{ key: 'result', label: 'Résultat', options: [{ value: '', label: 'Tous les résultats' }, ...['success', 'denied', 'eligible', 'confirmed', 'unconfirmed', 'rejected', 'error', 'failed'].map((value) => ({ value, label: value }))] }, { key: 'event_type', label: 'Type d’événement' }, { key: 'user_id', label: 'ID utilisateur', type: 'number' }, { key: 'date_from', label: 'Depuis', type: 'date' }, { key: 'date_to', label: 'Jusqu’au', type: 'date' }], columns: [
      { key: 'created_at', label: 'Date et heure', format: (value) => this.formatDate(value) }, { key: 'user_id', label: 'Utilisateur' }, { key: 'actor_id', label: 'Acteur admin' },
      { key: 'session_id', label: 'ID session' }, { key: 'event_type', label: 'Événement' }, { key: 'result', label: 'Résultat' }, { key: 'reason', label: 'Motif' },
    ] });
  }

  formatDate(value) { if (!value) return '—'; const date = new Date(value); return Number.isNaN(date.valueOf()) ? String(value) : date.toLocaleString('fr-FR'); }
}
