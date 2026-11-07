"""
Gestion de la rétention des événements d'audit.

Ce module permet de purger automatiquement les anciens événements d'audit
après une période de rétention configurée.

Désactivé par défaut (retention_days=0) jusqu'à approbation institutionnelle.
"""
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models.access import AccessEvent


def purge_old_events(db: Session, retention_days: int, now: datetime | None = None) -> int:
    """
    Supprime les événements d'audit plus anciens que la période de rétention.
    
    Paramètres:
    - retention_days: nombre de jours à conserver (0 = pas de purge)
    - now: timestamp de référence (par défaut: maintenant)
    
    Retourne le nombre d'événements supprimés.
    """
    if retention_days < 0:
        raise ValueError("La durée de conservation ne peut pas être négative")
    if retention_days == 0:
        return 0
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now doit contenir un fuseau horaire")
    cutoff = now - timedelta(days=retention_days)
    deleted = db.query(AccessEvent).filter(AccessEvent.created_at < cutoff).delete(synchronize_session=False)
    db.commit()
    return deleted
