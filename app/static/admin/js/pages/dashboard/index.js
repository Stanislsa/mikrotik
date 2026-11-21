import { dashboardService } from '../../services/dashboard.service.js';
import { eventsService } from '../../services/events.service.js';
import { DataTable } from '../../components/table.js';
import { loader } from '../../components/loader.js';
import { api } from '../../core/api.js';
import { TemplateLoader } from '../../core/template-loader.js';

/** Dashboard based only on API-provided counts, router health and audit events. */
export class DashboardPage {
  constructor({ root, notify, navigate }) { this.root = root; this.notify = notify; this.navigate = navigate; }

  async render() {
    TemplateLoader.attachPageStyles('dashboard');
    const fragment = await TemplateLoader.load('/static/admin/templates/pages/dashboard.html');
    fragment.querySelector('.dashboard-page').dataset.page = 'dashboard';
    const body = fragment.querySelector('[data-slot="content"]');
    fragment.querySelector('[data-action="refresh"]').addEventListener('click', () => this.render());
    body.append(loader.render('Chargement des indicateurs…'));
    this.root.replaceChildren(fragment);
    try {
      const [data, events, application, database] = await Promise.all([dashboardService.get(), eventsService.list({ limit: 5 }), api.request('/api/health'), api.request('/api/health/db')]);
      body.replaceChildren(this.renderMetrics(data), this.renderServices(application, database, data.router), this.renderRecent(events), this.renderErrors(data.recent_errors), this.renderQuickActions());
    } catch (error) {
      const state = loader.empty('Impossible de charger le tableau de bord', error.message); state.classList.add('panel', 'error-panel');
      const retry = TemplateLoader.fragment('action-button').querySelector('button'); retry.className = 'button-secondary'; retry.textContent = 'Réessayer'; retry.addEventListener('click', () => this.render()); state.append(retry); body.replaceChildren(state);
    }
  }
  renderMetrics(data) {
    const grid = TemplateLoader.fragment('stat-grid').querySelector('.stats');
    for (const [label, value] of [['Comptes actifs', data.users_active], ['Comptes désactivés', data.users_disabled], ['Sessions actives', data.sessions_active], ['Sessions en attente', data.sessions_pending], ['Accès autorisés', data.access_allowed], ['Accès refusés', data.access_denied], ['Exceptions actives', data.exceptions_active]]) {
      const card = TemplateLoader.fragment('stat-card').querySelector('.stat');
      card.querySelector('[data-slot="value"]').textContent = String(value);
      card.querySelector('[data-slot="label"]').textContent = label;
      grid.append(card);
    }
    return grid;
  }

  renderServices(application = {}, database = {}, router = {}) {
    const panel = TemplateLoader.fragment('service-panel').querySelector('.router-panel');
    panel.querySelector('[data-slot="title"]').textContent = 'État des services';
    const rows = panel.querySelector('[data-slot="rows"]');
    for (const [name, value] of [['Application', application.status], ['Base de données', database.status], ['Routeur', router.status]]) {
      const line = TemplateLoader.fragment('health-row').querySelector('.network-health');
      line.querySelector('[data-slot="label"]').textContent = name;
      const badge = line.querySelector('[data-slot="badge"]');
      badge.classList.add(value === 'ok' ? 'status-active' : 'status-disabled');
      badge.textContent = value === 'ok' ? 'Disponible' : value === 'disabled' ? 'Non configuré' : 'Indisponible';
      rows.append(line);
    }
    panel.querySelector('[data-slot="detail"]').textContent = `Mode routeur : ${router.mode || 'non renseigné'}. Une décision métier ne vaut pas confirmation réseau.`;
    return panel;
  }

  renderErrors(errors = []) {
    const panel = TemplateLoader.fragment('dashboard-panel').querySelector('.recent-panel');
    panel.querySelector('[data-slot="title"]').textContent = 'Erreurs et résultats à surveiller';
    panel.querySelector('[data-slot="content"]').append(new DataTable({ columns: [{ key: 'created_at', label: 'Date', format: (value) => this.formatDate(value) }, { key: 'event_type', label: 'Événement' }, { key: 'result', label: 'Résultat' }, { key: 'reason', label: 'Détail' }], rows: errors, emptyTitle: 'Aucun incident récent', emptyDescription: 'Aucune erreur ou opération non confirmée récente.' }).render());
    return panel;
  }

  renderRecent(events = []) {
    const panel = TemplateLoader.fragment('dashboard-panel').querySelector('.recent-panel');
    panel.querySelector('[data-slot="title"]').textContent = 'Activité récente';
    panel.querySelector('[data-slot="content"]').append(new DataTable({ columns: [{ key: 'created_at', label: 'Date', format: (value) => this.formatDate(value) }, { key: 'event_type', label: 'Événement' }, { key: 'result', label: 'Résultat' }, { key: 'user_id', label: 'ID utilisateur' }], rows: events, emptyTitle: 'Aucun événement récent', emptyDescription: 'Le journal ne contient pas d’événement à afficher.' }).render());
    return panel;
  }

  renderQuickActions() {
    const panel = TemplateLoader.fragment('quick-panel').querySelector('.quick-panel');
    const actions = panel.querySelector('[data-slot="actions"]');
    for (const [page, label] of [['users', 'Gérer les utilisateurs'], ['teachers', 'Gérer les enseignants'], ['rooms', 'Gérer les salles'], ['sessions', 'Consulter les sessions']]) {
      const button = TemplateLoader.fragment('quick-action').querySelector('button');
      button.textContent = `${label} →`; button.addEventListener('click', () => this.navigate(page)); actions.append(button);
    }
    return panel;
  }
  formatDate(value) { if (!value) return '—'; const date = new Date(value); return Number.isNaN(date.valueOf()) ? String(value) : date.toLocaleString('fr-FR'); }
}
