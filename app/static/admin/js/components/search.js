import { TemplateLoader } from '../core/template-loader.js';

/** Clone le contrôle HTML de recherche et lui associe son comportement. */
export function createSearch({ label = 'Rechercher', placeholder = label, onInput, value = '' } = {}) {
  const input = TemplateLoader.fragment('search').querySelector('input');
  input.setAttribute('aria-label', label);
  input.placeholder = placeholder;
  input.value = value;
  input.addEventListener('input', (event) => onInput?.(event.target.value));
  return input;
}
