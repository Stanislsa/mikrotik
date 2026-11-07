"""Compatibilité d'import vers le service de décision unique."""
from app.services.decision_service import evaluate_access

__all__ = ["evaluate_access"]