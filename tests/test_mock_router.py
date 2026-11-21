import asyncio
import pytest
from app.config import settings
from app.router_adapter import MockRouterAdapter, RouterAdapter, RouterOSApiSslAdapter, RouterOSRestAdapter, create_router_adapter


def test_mock_success_confirms_authorization_and_revoke():
    adapter = MockRouterAdapter("success")
    authorized = asyncio.run(adapter.authorize("DEMO-001", "192.0.2.10"))
    assert authorized.attempted and authorized.confirmed and authorized.allowed
    revoked = asyncio.run(adapter.revoke(authorized.reference))
    assert revoked.attempted and revoked.confirmed


def test_mock_rejection_is_a_confirmed_denial():
    result = asyncio.run(MockRouterAdapter("reject").authorize("DEMO-001"))
    assert result.confirmed is True
    assert result.allowed is False


def test_mock_offline_does_not_claim_authorization():
    adapter = MockRouterAdapter("offline")
    result = asyncio.run(adapter.authorize("DEMO-001"))
    assert result.attempted is True
    assert result.confirmed is False
    assert result.allowed is None
    assert asyncio.run(adapter.health())["status"] == "unavailable"


def test_mock_timeout_and_missing_confirmation_stay_unconfirmed():
    for scenario in ("timeout", "unconfirmed"):
        result = asyncio.run(MockRouterAdapter(scenario).authorize("DEMO-001"))
        assert result.confirmed is False
        assert result.allowed is None


def test_mock_can_confirm_access_then_fail_revocation():
    adapter = MockRouterAdapter("revoke_error")
    access = asyncio.run(adapter.authorize("DEMO-001"))
    assert access.confirmed and access.allowed
    assert asyncio.run(adapter.revoke(access.reference)).confirmed is False


def test_factory_selects_only_implemented_safe_modes(monkeypatch):
    monkeypatch.setattr(settings, "router_mode", "dry_run")
    assert isinstance(create_router_adapter(), RouterAdapter)

    monkeypatch.setattr(settings, "router_mode", "mock")
    assert isinstance(create_router_adapter(), MockRouterAdapter)

    monkeypatch.setattr(settings, "router_mode", "real")
    monkeypatch.setattr(settings, "router_protocol", "rest_https")
    monkeypatch.setattr(settings, "router_host", "router.invalid")
    monkeypatch.setattr(settings, "router_username", "lab-user")
    monkeypatch.setattr(settings, "router_password", __import__("pydantic").SecretStr("lab-password"))
    monkeypatch.setattr(settings, "router_verify_tls", True)
    adapter = create_router_adapter()
    assert isinstance(adapter, RouterOSRestAdapter)
    result = asyncio.run(adapter.authorize("DEMO-001"))
    assert result.detail == "authorization_owned_by_radius"

    monkeypatch.setattr(settings, "router_protocol", "api_ssl")
    monkeypatch.setattr(settings, "router_api_ssl_port", 8729)
    monkeypatch.setattr(settings, "router_tls_ca_file", "/tmp/router-ca.crt")
    adapter = create_router_adapter()
    assert isinstance(adapter, RouterOSApiSslAdapter)
    assert adapter.port == 8729
    assert adapter.ca_file == "/tmp/router-ca.crt"

def test_routeros_rest_requires_verified_https():
    with pytest.raises(ValueError, match="TLS verification"):
        RouterOSRestAdapter("router.invalid", 443, "lab", "secret", verify_tls=False)
