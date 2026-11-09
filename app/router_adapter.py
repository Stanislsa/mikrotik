"""Compatibilité d'import: l'adaptateur unique est dans app.adapters.router_adapter."""
from app.adapters.router_adapter import ApplyResult, RouterAdapter, MockRouterAdapter, RouterOSRestAdapter, create_router_adapter, router, safe_authorize, safe_revoke, safe_health

__all__ = ["ApplyResult", "RouterAdapter", "MockRouterAdapter", "RouterOSRestAdapter", "create_router_adapter", "router", "safe_authorize", "safe_revoke", "safe_health"]