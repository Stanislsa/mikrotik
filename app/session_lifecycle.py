"""Compatibilité d'import vers le service de cycle des sessions."""
from app.services.session_service import expire_due_sessions

__all__ = ["expire_due_sessions"]