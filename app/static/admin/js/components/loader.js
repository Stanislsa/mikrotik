import { TemplateLoader } from '../core/template-loader.js';

/** États de chargement et états vides construits depuis les modèles HTML partagés. */
export class Loader {
  render(label = 'Chargement…') {
    const region = TemplateLoader.fragment('loading').querySelector('.loading-state');
    region.querySelector('[data-slot="message"]').textContent = label;
    return region;
  }

  empty(title, description = '') {
    const region = TemplateLoader.fragment('empty').querySelector('.empty-state');
    region.querySelector('[data-slot="title"]').textContent = title;
    const detail = region.querySelector('[data-slot="description"]');
    detail.textContent = description;
    detail.hidden = !description;
    return region;
  }
}

export const loader = new Loader();
