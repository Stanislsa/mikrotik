"""
Adaptateurs entre la logique métier et le réseau MikroTik.

Le mode dry_run (par défaut) n'envoie aucune commande réelle. Le mode mock
simule les réponses sans contacter un équipement. Les adaptateurs REST HTTPS
et API SSL peuvent vérifier l'état du routeur, lire les sessions HotSpot et
révoquer une session identifiée. L'autorisation des accès reste portée par
RADIUS. La compatibilité et le cycle complet doivent être validés sur le
matériel et la version RouterOS ciblés avant déploiement.
"""
import asyncio
import httpx
from urllib.parse import quote
from dataclasses import dataclass
from uuid import uuid4
from app.core.config import settings
from app.adapters.routeros_api_ssl import RouterOSApiSslClient, api_ssl_session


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



class RouterOSRestAdapter(RouterAdapter):
    """RouterOS REST over verified HTTPS. Access grants remain owned by RADIUS."""

    def __init__(self, host: str, port: int, username: str, password: str, verify_tls: bool = True, timeout: float = 3.0, ca_file: str = ""):
        if not verify_tls:
            raise ValueError("RouterOS REST TLS verification is mandatory")
        if not host or "/" in host or "://" in host:
            raise ValueError("ROUTER_HOST must be a hostname or IP without a URL scheme")
        self.base_url = f"https://{host}:{port}/rest"
        self.auth = (username, password)
        self.verify_tls = ca_file or verify_tls
        self.timeout = timeout

    def _client(self):
        return httpx.AsyncClient(base_url=self.base_url, auth=self.auth, verify=self.verify_tls, timeout=self.timeout)

    async def health(self) -> dict:
        async with self._client() as client:
            response = await client.get("/system/resource")
            response.raise_for_status()
        return {"status": "ok", "mode": "real", "protocol": "rest_https"}

    async def authorize(self, matricule: str, client_ip: str | None = None) -> ApplyResult:
        return ApplyResult(False, False, None, None, "authorization_owned_by_radius")

    async def active_sessions(self) -> list[dict]:
        async with self._client() as client:
            response = await client.get("/ip/hotspot/active")
            response.raise_for_status()
            result = response.json()
        return result if isinstance(result, list) else []

    async def find_active_session(self, username: str, client_ip: str | None, mac_address: str | None) -> str | None:
        matches = []
        for item in await self.active_sessions():
            if item.get("user") != username:
                continue
            if client_ip and item.get("address") != client_ip:
                continue
            if mac_address and str(item.get("mac-address", "")).upper() != mac_address.upper():
                continue
            if item.get(".id"):
                matches.append(str(item[".id"]))
        return matches[0] if len(matches) == 1 else None

    async def revoke(self, reference: str | None) -> ApplyResult:
        if not reference or len(reference) > 80 or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789*._-" for ch in reference):
            return ApplyResult(False, False, None, reference, "invalid_router_session_reference")
        async with self._client() as client:
            response = await client.delete("/ip/hotspot/active/" + quote(reference, safe="*"))
            if response.status_code == 404:
                return ApplyResult(True, True, None, reference, "router_session_already_absent")
            response.raise_for_status()
            verify = await client.get("/ip/hotspot/active")
            verify.raise_for_status()
            active = verify.json()
        still_active = isinstance(active, list) and any(str(item.get(".id")) == reference for item in active)
        return ApplyResult(True, not still_active, None, reference, "router_revocation_confirmed" if not still_active else "router_session_still_active")


class RouterOSApiSslAdapter(RouterAdapter):
    """Native RouterOS API over TLS, suitable for RouterOS 6.49.x and later."""

    def __init__(self, host: str, port: int, username: str, password: str,
                 verify_tls: bool = True, timeout: float = 3.0, ca_file: str = ""):
        if not verify_tls:
            raise ValueError("RouterOS API SSL TLS verification is mandatory")
        # Reuse the native client validation without opening a network connection.
        RouterOSApiSslClient(host, port, username, password, ca_file=ca_file, timeout=timeout)
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.verify_tls = verify_tls
        self.ca_file = ca_file
        self.timeout = timeout

    async def health(self) -> dict:
        async with api_ssl_session(self.host, self.port, self.username, self.password,
                                   ca_file=self.ca_file, timeout=self.timeout) as client:
            await client.command("/system/resource/print", ((".proplist", "version,board-name"),))
        return {"status": "ok", "mode": "real", "protocol": "api_ssl"}

    async def authorize(self, matricule: str, client_ip: str | None = None) -> ApplyResult:
        return ApplyResult(False, False, None, None, "authorization_owned_by_radius")

    async def active_sessions(self) -> list[dict]:
        async with api_ssl_session(self.host, self.port, self.username, self.password,
                                   ca_file=self.ca_file, timeout=self.timeout) as client:
            return await client.command(
                "/ip/hotspot/active/print",
                ((".proplist", ".id,user,address,mac-address"),),
            )

    async def find_active_session(self, username: str, client_ip: str | None,
                                  mac_address: str | None) -> str | None:
        matches = []
        for item in await self.active_sessions():
            if item.get("user") != username:
                continue
            if client_ip and item.get("address") != client_ip:
                continue
            if mac_address and item.get("mac-address", "").upper() != mac_address.upper():
                continue
            if item.get(".id"):
                matches.append(item[".id"])
        return matches[0] if len(matches) == 1 else None

    async def revoke(self, reference: str | None) -> ApplyResult:
        if not reference or len(reference) > 80 or any(
            ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789*._-"
            for ch in reference
        ):
            return ApplyResult(False, False, None, reference, "invalid_router_session_reference")
        async with api_ssl_session(self.host, self.port, self.username, self.password,
                                   ca_file=self.ca_file, timeout=self.timeout) as client:
            current = await client.command(
                "/ip/hotspot/active/print", ((".proplist", ".id"),)
            )
            if not any(item.get(".id") == reference for item in current):
                return ApplyResult(True, True, None, reference, "router_session_already_absent")
            await client.command("/ip/hotspot/active/remove", ((".id", reference),))
            active = await client.command(
                "/ip/hotspot/active/print", ((".proplist", ".id"),)
            )
        still_active = any(item.get(".id") == reference for item in active)
        return ApplyResult(
            True,
            not still_active,
            None,
            reference,
            "router_revocation_confirmed" if not still_active else "router_session_still_active",
        )

def create_router_adapter() -> RouterAdapter:
    """
    Fabrique d'adaptateur selon la configuration ROUTER_MODE.
    
    - mock: retourne MockRouterAdapter avec le scénario configuré
    - dry_run ou autre: retourne RouterAdapter de base (désactivé)
    - real: utilise API SSL ou REST HTTPS selon ROUTER_PROTOCOL
    """
    if settings.router_mode == "mock":
        return MockRouterAdapter(settings.mock_router_scenario)
    if settings.router_mode == "dry_run":
        return RouterAdapter()
    if settings.router_mode == "real":
        password = settings.router_password.get_secret_value() if settings.router_password else ""
        if not settings.router_host or not settings.router_username or not password or not settings.router_verify_tls:
            raise RuntimeError("ROUTER_MODE=real exige hôte, identifiant, mot de passe et TLS vérifié")
        if settings.router_protocol == "rest_https":
            return RouterOSRestAdapter(
                settings.router_host, settings.router_port, settings.router_username,
                password, settings.router_verify_tls, ca_file=settings.router_tls_ca_file,
            )
        if settings.router_protocol == "api_ssl":
            return RouterOSApiSslAdapter(
                settings.router_host, settings.router_api_ssl_port, settings.router_username,
                password, settings.router_verify_tls, ca_file=settings.router_tls_ca_file,
            )
        raise RuntimeError("Protocole RouterOS non pris en charge")
    raise RuntimeError("Mode routeur non pris en charge")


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

