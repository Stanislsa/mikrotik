const documentCache = new Map();
const componentFragments = new Map();
const attachedPageStyles = new Set();

/** Charge puis clone des fragments HTML dédiés, séparés des contrôleurs JS. */
export class TemplateLoader {
  static async load(path, templateId = null) {
    if (!documentCache.has(path)) {
      documentCache.set(path, fetch(path).then(async (response) => {
        if (!response.ok) throw new Error(`Impossible de charger le modèle HTML (${response.status}).`);
        return new DOMParser().parseFromString(await response.text(), 'text/html');
      }));
    }
    const parsed = await documentCache.get(path);
    const template = templateId ? parsed.querySelector(`#${templateId}`) : parsed.querySelector('template');
    if (!template) throw new Error(`Modèle HTML introuvable : ${templateId || path}.`);
    return template.content.cloneNode(true);
  }

  static async initializeComponents(path = '/static/admin/templates/components.html') {
    const response = await fetch(path, { signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error(`Impossible de charger les composants de l’administration (HTTP ${response.status}).`);
    const parsed = new DOMParser().parseFromString(await response.text(), 'text/html');
    const templates = parsed.querySelectorAll('template[id]');
    if (!templates.length || !parsed.querySelector('#gate-loading') || !parsed.querySelector('#gate-error')) {
      throw new Error('Les composants de démarrage de l’administration sont incomplets.');
    }
    for (const template of templates) componentFragments.set(template.id, template.content);
  }

  static fragment(id) {
    const template = componentFragments.get(id);
    if (!template) throw new Error(`Le modèle HTML partagé « ${id} » n’a pas été initialisé.`);
    return template.cloneNode(true);
  }

  static attachPageStyles(pageId) {
    const stylesheet = document.querySelector('#page-stylesheet');
    if (!stylesheet) throw new Error('Le lien CSS de page est absent du document principal.');
    stylesheet.href = `/static/admin/css/pages/${pageId}.css`;
    stylesheet.disabled = false;
  }
}
