/**
 * Fonctions utilitaires
 * Manipulation DOM, formatage, validation
 */

/**
 * Sélecteur DOM simplifié
 * @param {string} selector - Sélecteur CSS
 * @returns {Element|null}
 */
export function $(selector) {
  return document.querySelector(selector);
}

/**
 * Sélecteur DOM multiple
 * @param {string} selector - Sélecteur CSS
 * @returns {NodeList}
 */
export function $$(selector) {
  return document.querySelectorAll(selector);
}

/**
 * Encode une chaîne pour utilisation dans une URL
 * @param {string} str - Chaîne à encoder
 * @returns {string}
 */
export function encodeURIComponent(str) {
  return window.encodeURIComponent(str);
}

/**
 * Formate une date en chaîne lisible
 * @param {string|Date} date - Date à formater
 * @returns {string}
 */
export function formatDate(date) {
  if (!date) return '—';
  const d = new Date(date);
  return d.toLocaleDateString('fr-FR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  });
}

/**
 * Formate un jour de la semaine (0-6) en français
 * @param {number} weekday - Jour de la semaine (0=lundi)
 * @returns {string}
 */
export function formatWeekday(weekday) {
  if (weekday == null) return 'Ponctuel';
  const days = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
  return days[weekday] || String(weekday);
}

/**
 * Échappe une chaîne pour éviter XSS
 * @param {string} str - Chaîne à échapper
 * @returns {string}
 */
export function escapeHtml(str) {
  if (str == null) return '';
  const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(str).replace(/[&<>"']/g, (character) => entities[character]);
}
/**
 * Débouce une fonction
 * @param {Function} func - Fonction à débouncer
 * @param {number} wait - Délai en ms
 * @returns {Function}
 */
export function debounce(func, wait = 300) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}
