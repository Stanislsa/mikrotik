"""Compatibilité d'import vers les fonctions de sécurité centrales."""
from app.core.security import hash_password, verify_password, role_names, assign_role

__all__ = ["hash_password", "verify_password", "role_names", "assign_role"]