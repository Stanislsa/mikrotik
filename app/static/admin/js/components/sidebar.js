/** Sidebar behavior: active item, collapsible desktop mode and mobile drawer. */
export class Sidebar {
  constructor({ element, toggle, router, auth }) {
    this.element = element; this.toggleButton = toggle; this.router = router; this.auth = auth;
    this.collapsed = false;
    this.toggleButton.addEventListener('click', () => this.toggle());
  }

  toggle() {
    if (window.matchMedia('(max-width: 760px)').matches) {
      const open = this.element.classList.toggle('is-open');
      this.toggleButton.setAttribute('aria-expanded', String(open));
      this.toggleButton.setAttribute('aria-label', open ? 'Fermer le menu' : 'Ouvrir le menu');
      return;
    }
    this.collapsed = !this.collapsed;
    document.body.classList.toggle('sidebar-collapsed', this.collapsed);
    this.toggleButton.setAttribute('aria-expanded', String(!this.collapsed));
    this.toggleButton.setAttribute('aria-label', this.collapsed ? 'Développer le menu' : 'Rétracter le menu');
  }

  renderActive(page) {
    this.element.querySelectorAll('a[data-view]').forEach((link) => {
      const active = link.dataset.view === page;
      link.classList.toggle('is-active', active);
      if (active) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
    });
  }

  applyPermissions() {
    this.element.querySelectorAll('a[data-view]').forEach((link) => {
      const route = this.router.constructor.ROUTES?.[link.dataset.view];
      const canRead = this.router.canAccess(link.dataset.view, this.auth);
      const unavailable = !route?.readApi && link.dataset.view !== 'dashboard';
      link.hidden = !canRead;
      link.classList.toggle('is-unavailable', unavailable);
      link.setAttribute('aria-disabled', String(unavailable));
      if (unavailable) {
        link.removeAttribute('href');
        link.querySelector('.nav-status')?.replaceChildren(document.createTextNode('API à venir'));
      } else link.querySelector('.nav-status')?.remove();
    });
  }
}
