"""
Couche adaptateurs (intégration externe).

Contient les adaptateurs pour l'intégration avec les équipements réseau.
"""
from app.adapters.router_adapter import (
    RouterOSApiSslAdapter,
    RouterOSRestAdapter,
    router,
    create_router_adapter,
    safe_authorize,
    safe_revoke,
    safe_health,
)

__all__ = [
    "RouterOSApiSslAdapter",
    "RouterOSRestAdapter",
    "router",
    "create_router_adapter",
    "safe_authorize",
    "safe_revoke",
    "safe_health",
]
