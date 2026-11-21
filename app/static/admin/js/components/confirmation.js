import { TemplateLoader } from '../core/template-loader.js';

/** Promise-based confirmation dialog with structure in components.html. */
export function confirmAction(message, { confirmLabel = 'Confirmer', cancelLabel = 'Annuler' } = {}) {
  const dialog = TemplateLoader.fragment('confirmation').querySelector('dialog');
  dialog.querySelector('[data-slot="message"]').textContent = message;
  const cancel = dialog.querySelector('[data-action="cancel"]'); cancel.textContent = cancelLabel;
  const confirm = dialog.querySelector('[data-action="confirm"]'); confirm.textContent = confirmLabel;
  document.body.append(dialog);
  return new Promise((resolve) => {
    const finish = (value) => { dialog.close(); dialog.remove(); resolve(value); };
    cancel.addEventListener('click', () => finish(false)); confirm.addEventListener('click', () => finish(true));
    dialog.addEventListener('cancel', (event) => { event.preventDefault(); finish(false); }, { once: true });
    dialog.showModal(); confirm.focus();
  });
}
