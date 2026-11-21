import { ApiError, NetworkError, api } from './core/api.js';
import { AuthService } from './core/auth.js';
import { AdminRouter, ROUTES } from './core/router.js';
import { state } from './core/state.js';
import { Sidebar } from './components/sidebar.js';
import { Header } from './components/header.js';
import { NotificationCenter } from './components/notification.js';
import { loader } from './components/loader.js';
import { TemplateLoader } from './core/template-loader.js';
import { LoginPage } from './pages/authentication/index.js';
import { DashboardPage } from './pages/dashboard/index.js';
import { UsersPage } from './pages/users/index.js';
import { TeachersPage } from './pages/teachers/index.js';
import { RoomsPage } from './pages/rooms/index.js';
import { SessionsPage } from './pages/sessions/index.js';
import { EventsPage } from './pages/events/index.js';
import { ProgramsPage } from './pages/programs/index.js';
import { LevelsPage } from './pages/levels/index.js';
import { GroupsPage } from './pages/groups/index.js';
import { CoursesPage } from './pages/courses/index.js';
import { TimetablePage } from './pages/timetable/index.js';
import { ExceptionsPage } from './pages/exceptions/index.js';

class AdminApplication {
  constructor() {
    this.gate = document.querySelector('#session-gate');
    this.workspace = document.querySelector('#workspace');
    this.outlet = document.querySelector('#page-outlet');
    this.auth = new AuthService(api);
    this.notifications = new NotificationCenter(document.querySelector('#toast-region'));
    this.header = new Header({ userName: document.querySelector('#user-name'), userRole: document.querySelector('#user-role'), avatar: document.querySelector('#user-avatar'), breadcrumb: document.querySelector('#breadcrumb-current') });
    this.router = new AdminRouter({ onChange: (page, definition) => this.renderPage(page, definition), onDenied: (page) => this.handleDenied(page) });
    this.router.setAuth(this.auth);
    this.router.setUnavailableHandler((page) => this.handleUnavailable(page));
    this.sidebar = new Sidebar({ element: document.querySelector('#sidebar'), toggle: document.querySelector('#sidebar-toggle'), router: this.router, auth: this.auth });
    this.loginPage = new LoginPage({ root: document.querySelector('#gate-content'), auth: this.auth, onAuthenticated: (user) => this.enterWorkspace(user), onError: () => {} });
    this.bindGlobalEvents();
    this.initialize();
  }

  bindGlobalEvents() {
    document.querySelector('#logout').addEventListener('click', () => this.logout());
    window.addEventListener('admin:session-expired', () => this.handleSessionExpired());
    window.addEventListener('offline', () => this.notifications.show('La connexion réseau semble indisponible.', 'error', 0));
    window.addEventListener('online', () => this.notifications.show('La connexion réseau est rétablie.', 'success'));
  }

  async initialize() {
    this.showLoading('Vérification de votre session…');
    try {
      const user = await this.auth.getCurrentUser();
      await this.enterWorkspace(user);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) this.showLogin();
      else this.showGate(error.message || 'Impossible de vérifier la session.', true);
    }
  }

  async enterWorkspace(user) {
    if (!this.auth.canAccessAdmin()) {
      try { await this.auth.logout(); } catch { /* The backend session may already have expired. */ }
      throw new Error('Ce compte ne dispose pas d’un rôle autorisé à accéder à l’administration.');
    }
    this.auth.user = user;
    state.update({ user });
    this.header.setUser(user, this.auth.getRoleLabel());
    this.sidebar.applyPermissions();
    this.gate.hidden = true;
    this.workspace.hidden = false;
    const page = this.router.current;
    if (!this.router.canAccess(page, this.auth)) {
      this.notifications.show('Votre rôle est limité à la gestion des horaires.', 'info');
      this.router.navigate('timetable', { auth: this.auth, replace: true });
      return;
    }
    this.router.navigate(page, { auth: this.auth, replace: true });
  }

  async renderPage(page, definition = ROUTES[page]) {
    if (!definition) return;
    document.querySelector('#sidebar').classList.remove('is-open');
    document.querySelector('#sidebar-toggle').setAttribute('aria-expanded', 'false');
    state.update({ page });
    this.sidebar.renderActive(page);
    this.header.setPage(definition.title);
    this.outlet.replaceChildren(loader.render(`Chargement de ${definition.title.toLocaleLowerCase('fr')}…`));
    const context = { root: this.outlet, notify: (message, type, duration) => this.notifications.show(message, type, duration), navigate: (destination) => this.router.navigate(destination, { auth: this.auth }) };
    const pages = {
      dashboard: () => new DashboardPage(context),
      users: () => new UsersPage(context),
      teachers: () => new TeachersPage(context),
      rooms: () => new RoomsPage(context),
      sessions: () => new SessionsPage(context),
      events: () => new EventsPage(context),
      programs: () => new ProgramsPage(context),
      levels: () => new LevelsPage(context),
      groups: () => new GroupsPage(context),
      courses: () => new CoursesPage(context),
      timetable: () => new TimetablePage(context),
      exceptions: () => new ExceptionsPage(context),
    };
    if (pages[page]) {
      await pages[page]().render();
      return;
    }
    const fragment = await TemplateLoader.load('/static/admin/templates/system.html', 'unavailable');
    fragment.querySelector('[data-slot="title"]').textContent = definition.title;
    const empty = loader.empty('Page en attente de l’API', 'Aucune requête de lecture ni donnée fictive n’est utilisée dans cette vue.'); empty.classList.add('panel', 'unavailable-panel');
    fragment.querySelector('[data-slot="empty"]').replaceWith(empty);
    this.outlet.replaceChildren(fragment);
  }

  showLoading(message) {
    this.gate.hidden = false; this.workspace.hidden = true;
    const content = document.querySelector('#gate-content');
    const fragment = TemplateLoader.fragment('gate-loading');
    fragment.querySelector('[data-slot="loader"]').replaceWith(loader.render(message));
    content.replaceChildren(fragment);
  }

  showLogin(message = '') {
    this.gate.hidden = false; this.workspace.hidden = true;
    document.querySelector('#gate-content').className = '';
    this.loginPage.render(message);
  }

  showGate(message, isError = false) {
    this.gate.hidden = false; this.workspace.hidden = true;
    const content = document.querySelector('#gate-content');
    const fragment = TemplateLoader.fragment('gate-error');
    fragment.querySelector('[data-slot="message"]').textContent = message;
    fragment.querySelector('.gate-card').classList.toggle('gate-error', isError);
    if (isError) {
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.className = 'button-primary';
      retry.textContent = 'Réessayer';
      retry.addEventListener('click', () => this.initialize());
      fragment.querySelector('.gate-card').append(retry);
    }
    content.replaceChildren(fragment);
  }
  handleDenied(page) {
    this.notifications.show(`Votre rôle ne permet pas d’accéder à « ${ROUTES[page]?.title || page} ».`, 'error');
    this.router.navigate('timetable', { auth: this.auth, replace: true });
  }

  handleUnavailable(page) { this.router.navigate(page, { auth: this.auth }); }

  handleSessionExpired() {
    state.clearSession(); this.auth.user = null; this.showLogin('Votre session a expiré. Reconnectez-vous pour continuer.');
  }

  async logout() {
    try {
      await this.auth.logout(); state.clearSession();
      this.router.current = 'dashboard';
      window.history.replaceState({ page: 'dashboard' }, '', '/admin');
      this.showLogin('Vous êtes déconnecté.');
    } catch (error) { this.notifications.show(error.message, 'error', 0); }
  }
}

try {
  await TemplateLoader.initializeComponents();
  new AdminApplication();
} catch (error) {
  const content = document.querySelector('#gate-content');
  if (content) {
    const card = document.createElement('section');
    card.className = 'gate-card gate-error';
    const heading = document.createElement('h1');
    heading.textContent = 'Administration indisponible';
    const message = document.createElement('p');
    message.textContent = error?.message || 'Le démarrage de l’administration a échoué.';
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.className = 'button-primary';
    retry.textContent = 'Réessayer';
    retry.addEventListener('click', () => window.location.reload());
    card.append(heading, message, retry);
    content.replaceChildren(card);
  }
}
