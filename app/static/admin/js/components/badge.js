import { TemplateLoader } from '../core/template-loader.js';

const STATUS_LABELS = Object.freeze({ active: 'Actif', disabled: 'Désactivé', inactive: 'Inactif', pending: 'En attente', denied: 'Refusé', revoked: 'Révoqué', revoke_pending: 'Révocation en attente', closed: 'Fermé' });

/** Clone le modèle HTML du badge puis lui applique la valeur métier. */
export function createStatusBadge(status) {
  const badge = TemplateLoader.fragment('status-badge').querySelector('.status-badge');
  const safeStatus = String(status || 'unknown').toLowerCase().replace(/[^a-z0-9_-]/g, '');
  badge.classList.add(`status-${safeStatus}`);
  badge.textContent = STATUS_LABELS[safeStatus] || status || 'Inconnu';
  return badge;
}
