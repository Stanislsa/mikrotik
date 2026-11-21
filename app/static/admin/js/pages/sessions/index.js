import { ReadOnlyPage } from '../shared/read-only-page.js';
import { sessionsService } from '../../services/sessions.service.js';
import { confirmAction } from '../../components/confirmation.js';
import { TemplateLoader } from '../../core/template-loader.js';

export class SessionsPage extends ReadOnlyPage {
  constructor({ root, notify }) {
    super({ root, service: sessionsService, notify, pageId: 'sessions', title: 'Sessions d’accès', description: 'Consultez, filtrez et révoquez les sessions réseau.', itemLabel: 'sessions', filters: [{ key: 'status', label: 'État de session', options: [{ value: '', label: 'Tous les états' }, ...['active', 'pending', 'revoke_pending', 'revoked', 'closed', 'expired', 'denied'].map((value) => ({ value, label: value }))] }, { key: 'date_from', label: 'Depuis', type: 'date' }, { key: 'date_to', label: 'Jusqu’au', type: 'date' }], columns: [
      { key: 'user_id', label: 'ID utilisateur' }, { key: 'started_at', label: 'Début', format: (value) => this.formatDate(value) },
      { key: 'expires_at', label: 'Expiration', format: (value) => this.formatDate(value) }, { key: 'status', label: 'État', type: 'status' },
      { key: 'decision', label: 'Décision métier' }, { key: 'network_result', label: 'Résultat réseau' }, { key: 'client_ip', label: 'Adresse IP' }, { key: 'mac_address', label: 'Adresse MAC' },
      { key: 'actions', label: 'Action', render: (_value, row) => this.action(row) },
    ] });
  }

  formatDate(value) { if (!value) return '—'; const date = new Date(value); return Number.isNaN(date.valueOf()) ? String(value) : date.toLocaleString('fr-FR'); }

  action(row) {
    const button = TemplateLoader.fragment('action-button').querySelector('button'); button.className = 'button-danger button-small'; button.textContent = 'Révoquer';
    button.disabled = !['active', 'pending', 'revoke_pending'].includes(row.status);
    button.addEventListener('click', async () => {
      if (!await confirmAction(`Révoquer la session #${row.id} ? Le résultat dépend de la confirmation du réseau.`, { confirmLabel: 'Révoquer' })) return;
      button.disabled = true;
      try { const result = await sessionsService.revoke(row.id); this.notify(result.status === 'revoke_pending' ? 'Révocation demandée, en attente de confirmation réseau.' : 'Session révoquée.', result.status === 'revoke_pending' ? 'info' : 'success'); await this.load(); }
      catch (error) { this.notify(error.message, 'error', 0); button.disabled = false; }
    });
    return button;
  }
}
