/** One history-based router for the existing /admin and /admin/{page} URLs. */
export const ROUTES = Object.freeze({
  dashboard: { title: 'Vue d’ensemble', roles: ['admin'], readApi: '/api/admin/dashboard' },
  users: { title: 'Utilisateurs', roles: ['admin'], readApi: '/api/admin/users' },
  teachers: { title: 'Enseignants', roles: ['admin'], readApi: '/api/admin/teachers' },
  rooms: { title: 'Salles', roles: ['admin'], readApi: '/api/admin/rooms' },
  programs: { title: 'Programmes', roles: ['admin'], readApi: '/api/admin/programs' },
  levels: { title: 'Niveaux', roles: ['admin'], readApi: '/api/admin/levels' },
  groups: { title: 'Groupes', roles: ['admin'], readApi: '/api/admin/groups' },
  courses: { title: 'Cours', roles: ['admin'], readApi: '/api/admin/courses' },
  timetable: { title: 'Emploi du temps', roles: ['admin', 'schedule_manager'], readApi: '/api/admin/timetable' },
  exceptions: { title: 'Exceptions', roles: ['admin'], readApi: '/api/admin/exceptions' },
  sessions: { title: 'Sessions', roles: ['admin'], readApi: '/api/admin/sessions' },
  events: { title: 'Événements', roles: ['admin'], readApi: '/api/admin/events' },
});

export class AdminRouter {
  constructor({ onChange, onDenied, initialPath = window.location.pathname }) {
    this.onChange = onChange;
    this.onDenied = onDenied;
    this.current = this.resolve(initialPath);
    this.handleClick = this.handleClick.bind(this);
    this.handlePopState = this.handlePopState.bind(this);
    document.addEventListener('click', this.handleClick);
    window.addEventListener('popstate', this.handlePopState);
  }

  resolve(path) {
    const segment = path.replace(/\/$/, '').split('/').pop();
    return Object.hasOwn(ROUTES, segment) ? segment : 'dashboard';
  }

  canAccess(page, auth) {
    const route = ROUTES[page];
    return Boolean(route && auth.canAccess(route.roles));
  }

  handleClick(event) {
    const link = event.target.closest('a[data-view]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.getAttribute('aria-disabled') === 'true') {
      this.onUnavailable?.(link.dataset.view);
      return;
    }
    this.navigate(link.dataset.view, { auth: this.auth });
  }

  handlePopState() {
    this.current = this.resolve(window.location.pathname);
    if (this.auth && !this.canAccess(this.current, this.auth)) {
      this.onDenied(this.current);
      return;
    }
    this.onChange(this.current, ROUTES[this.current]);
  }

  navigate(page, { auth = this.auth, replace = false } = {}) {
    if (!Object.hasOwn(ROUTES, page)) return false;
    if (auth && !this.canAccess(page, auth)) {
      this.onDenied(page);
      return false;
    }
    const path = `/admin/${page}`;
    if (window.location.pathname !== path) {
      const method = replace ? 'replaceState' : 'pushState';
      window.history[method]({ page }, '', path);
    }
    this.current = page;
    this.onChange(page, ROUTES[page]);
    return true;
  }

  setAuth(auth) {
    this.auth = auth;
  }

  setUnavailableHandler(handler) { this.onUnavailable = handler; }

  destroy() {
    document.removeEventListener('click', this.handleClick);
    window.removeEventListener('popstate', this.handlePopState);
  }
}

AdminRouter.ROUTES = ROUTES;
