"""Compatibilité d'import vers le service de rétention."""
from app.services.retention_service import purge_old_events

__all__ = ["purge_old_events"]