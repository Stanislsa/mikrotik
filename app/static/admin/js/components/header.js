/** Header content and identity are derived only from the authenticated /me response. */
export class Header {
  constructor({ userName, userRole, avatar, breadcrumb }) {
    this.userName = userName; this.userRole = userRole; this.avatar = avatar; this.breadcrumb = breadcrumb;
  }

  setUser(user, roleLabel) {
    const name = `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.matricule;
    this.userName.textContent = name;
    this.userRole.textContent = roleLabel;
    this.avatar.textContent = [...name][0]?.toLocaleUpperCase('fr') || '?';
  }

  setPage(title) { this.breadcrumb.textContent = title; }
}
