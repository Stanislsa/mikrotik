import { loader } from '../../components/loader.js';
import { TemplateLoader } from '../../core/template-loader.js';

/** Contrôleur POO du formulaire de connexion; sa structure est dans templates/pages/login.html. */
export class LoginPage {
  constructor({ root, auth, onAuthenticated, onError }) {
    this.root = root; this.auth = auth; this.onAuthenticated = onAuthenticated; this.onError = onError;
  }

  async render(message = '') {
    TemplateLoader.attachPageStyles('login');
    const fragment = await TemplateLoader.load('/static/admin/templates/pages/login.html');
    const form = fragment.querySelector('[data-slot="form"]');
    const matricule = fragment.querySelector('#admin-matricule');
    const password = fragment.querySelector('#admin-password');
    const notice = fragment.querySelector('[data-slot="error"]');
    const submit = fragment.querySelector('button[type="submit"]');
    if (message) { notice.textContent = message; notice.hidden = false; }
    fragment.querySelector('[data-action="toggle-password"]').addEventListener('change', (event) => {
      password.type = event.currentTarget.checked ? 'text' : 'password';
    });
    form.addEventListener('submit', (event) => this.submit(event, form, submit));
    this.root.replaceChildren(fragment);
    matricule.focus();
  }

  async submit(event, form, submit) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const values = Object.fromEntries(new FormData(form));
    submit.disabled = true; submit.replaceChildren(loader.render('Connexion…'));
    try {
      const user = await this.auth.login(values.matricule, values.password);
      await this.onAuthenticated(user);
    } catch (error) {
      this.onError(error);
      await this.render(error.message || 'Connexion impossible. Vérifiez vos identifiants.');
      document.querySelector('#admin-matricule').value = values.matricule;
    }
  }
}
