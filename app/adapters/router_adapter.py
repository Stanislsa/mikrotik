"""
Adaptateur réseau pour l'intégration MikroTik RouterOS.

Ce module définit une frontière claire entre la logique métier et le réseau.
Deux modes:
- dry_run (défaut): aucune commande réelle n'est envoyée
- mock: simulateur configurable pour les tests sans équipement

L'intégration réelle (API RouterOS, REST API, RADIUS) reste à implémenter.
"""
import asyncio
from dataclasses import dataclass
from uuid import uuid4
from app.core.config import settings


@dataclass
class ApplyResult:
    """
    Résultat d'une opération sur le routeur (autorisation ou révocation).
    
    Champs:
    - attempted: True si une tentative a été faite
    - confirmed: True si le routeur a confirmé l'opération
    - allowed: True si l'accès est autorisé (None si non déterminé)
    - reference: identifiant de la session sur le routeur
    - detail: message décrivant le résultat
    """
    attempted: bool
    confirmed: bool
    allowed: bool | None
    reference: str | None
    detail: str


class RouterAdapter:
    """
    Adaptateur de base en mode dry_run.
    
    Ne communique jamais avec un équipement réel.
    Retourne des résultats indiquant que l'intégration n'est pas configurée.
    """
    async def health(self) -> dict:
        return {"status": "disabled", "mode": "dry_run"}

    async def authorize(self, matricule: str, client_ip: str | None = None) -> ApplyResult:
        return ApplyResult(False, False, None, None, "router_integration_not_configured")

    async def revoke(self, reference: str | None) -> ApplyResult:
        return ApplyResult(False, False, None, reference, "router_integration_not_configured")


class MockRouterAdapter(RouterAdapter):
    """
    Simulateur de routeur pour les tests sans équipement physique.
    
    Scénarios configurables:
    - success: autorisation confirmée, révocation confirmée
    - reject: routeur refuse l'autorisation
    - offline: routeur indisponible
    - timeout: simulation d'un timeout réseau
    - unconfirmed: opération tentée mais non confirmée
    - revoke_error: autorisation OK mais erreur lors de la révocation
    
    N'envoie jamais de paquets ou commandes réels.
    """
    SCENARIOS = {"success", "reject", "offline", "timeout", "unconfirmed", "revoke_error"}

    def __init__(self, scenario: str = "success"):
        self.scenario = scenario if scenario in self.SCENARIOS else "unconfirmed"

    async def health(self) -> dict:
        status = "unavailable" if self.scenario == "offline" else "ok"
        return {"status": status, "mode": "mock", "scenario": self.scenario}

    async def authorize(self, matricule: str, client_ip: str | None = None) -> ApplyResult:
        """Simule une demande d'autorisation selon le scénario configuré."""
        if self.scenario in {"success", "revoke_error"}:
            return ApplyResult(True, True, True, f"mock-{uuid4().hex}", "simulated_authorization_confirmed")
        if self.scenario == "reject":
            return ApplyResult(True, True, False, None, "simulated_router_rejection")
        if self.scenario == "timeout":
            await asyncio.sleep(0.05)
            return ApplyResult(True, False, None, None, "simulated_router_timeout")
        return ApplyResult(True, False, None, None, f"simulated_{self.scenario}")

    async def revoke(self, reference: str | None) -> ApplyResult:
        """Simule une demande de révocation selon le scénario configuré."""
        if self.scenario in {"offline", "timeout", "unconfirmed", "revoke_error"}:
            if self.scenario == "timeout":
                await asyncio.sleep(0.05)
            return ApplyResult(True, False, None, reference, f"simulated_{self.scenario}")
        return ApplyResult(True, True, None, reference, "simulated_revocation_confirmed")


def create_router_adapter() -> RouterAdapter:
    """
    Fabrique d'adaptateur selon la configuration ROUTER_MODE.
    
    - mock: retourne MockRouterAdapter avec le scénario configuré
    - dry_run ou autre: retourne RouterAdapter de base (désactivé)
    """
    if settings.router_mode == "mock":
        return MockRouterAdapter(settings.mock_router_scenario)
    if settings.router_mode == "dry_run":
        return RouterAdapter()
    raise RuntimeError("ROUTER_MODE=real demande, aucun adaptateur RouterOS réel n'est configuré")


# Instance globale de l'adaptateur utilisée dans toute l'application
router = create_router_adapter()


async def safe_authorize(adapter: RouterAdapter, matricule: str, client_ip: str | None = None) -> ApplyResult:
    """
    Wrapper sécurisé pour l'autorisation.
    Capture toutes les exceptions et retourne un ApplyResult d'erreur.
    """
    try:
        return await adapter.authorize(matricule, client_ip)
    except Exception as error:
        return ApplyResult(True, False, None, None, f"router_adapter_error:{type(error).__name__}")


async def safe_revoke(adapter: RouterAdapter, reference: str | None) -> ApplyResult:
    """
    Wrapper sécurisé pour la révocation.
    Capture toutes les exceptions et retourne un ApplyResult d'erreur.
    """
    try:
        return await adapter.revoke(reference)
    except Exception as error:
        return ApplyResult(True, False, None, reference, f"router_adapter_error:{type(error).__name__}")


async def safe_health(adapter: RouterAdapter) -> dict:
    """
    Wrapper sécurisé pour le health check du routeur.
    Capture toutes les exceptions et retourne un statut unavailable.
    """
    try:
        return await adapter.health()
    except Exception as error:
        return {"status": "unavailable", "mode": settings.router_mode, "error_type": type(error).__name__}
