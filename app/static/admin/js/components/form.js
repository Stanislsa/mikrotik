import { TemplateLoader } from '../core/template-loader.js';

/** Contrôleur de formulaire qui applique les règles aux champs définis en HTML. */
export class FormBuilder {
  constructor({ fields = [], submitLabel = 'Enregistrer', onSubmit }) { this.fields = fields; this.submitLabel = submitLabel; this.onSubmit = onSubmit; }

  render() {
    const form = TemplateLoader.fragment('form').querySelector('form');
    for (const definition of this.fields) {
      const templateId = definition.options ? 'form-select' : 'form-field';
      const wrapper = TemplateLoader.fragment(templateId).querySelector('.field');
      const id = `field-${definition.name}-${crypto.randomUUID()}`;
      const label = wrapper.querySelector('label'); label.htmlFor = id; label.textContent = definition.label;
      const input = wrapper.querySelector('input,select');
      if (input.tagName === 'SELECT') {
        for (const option of definition.options) {
          const item = TemplateLoader.fragment('form-option').querySelector('option');
          item.value = option.value; item.textContent = option.label; input.append(item);
        }
      } else input.type = definition.type || 'text';
      input.id = id; input.name = definition.name; input.required = Boolean(definition.required);
      if (definition.value != null) input.value = definition.value;
      for (const attribute of ['autocomplete', 'min', 'minLength', 'max', 'maxLength', 'pattern', 'placeholder']) {
        if (definition[attribute] != null) input[attribute] = definition[attribute];
      }
      form.append(wrapper);
      if (definition.visibleWhen) {
        const { field: dependentName, equals } = definition.visibleWhen;
        const refreshVisibility = () => {
          const hidden = form.elements.namedItem(dependentName)?.value !== equals;
          wrapper.hidden = hidden; input.disabled = hidden; input.required = !hidden && Boolean(definition.required);
        };
        form.elements.namedItem(dependentName)?.addEventListener('change', refreshVisibility);
        refreshVisibility();
      }
    }
    const submit = TemplateLoader.fragment('form-submit').querySelector('button');
    submit.textContent = this.submitLabel; form.append(submit);
    form.addEventListener('submit', (event) => {
      event.preventDefault(); this.onSubmit?.(Object.fromEntries(new FormData(form)), form);
    });
    return form;
  }
}
