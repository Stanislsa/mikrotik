import asyncio

import pytest

from app.adapters import router_adapter as module
from app.adapters.router_adapter import RouterOSRestAdapter, safe_health, safe_revoke


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else []

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"http_{self.status_code}")

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, steps, calls, options):
        self.steps = steps
        self.calls = calls
        self.options = options

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, path):
        self.calls.append(("GET", path))
        method, expected_path, response = self.steps.pop(0)
        assert method == "GET" and expected_path == path
        if isinstance(response, Exception):
            raise response
        return response

    async def delete(self, path):
        self.calls.append(("DELETE", path))
        method, expected_path, response = self.steps.pop(0)
        assert method == "DELETE" and expected_path == path
        if isinstance(response, Exception):
            raise response
        return response


def install_fake_client(monkeypatch, steps):
    calls = []
    options = []

    def factory(**kwargs):
        options.append(kwargs)
        return FakeClient(steps, calls, kwargs)

    monkeypatch.setattr(module.httpx, "AsyncClient", factory)
    return calls, options


def test_routeros_adapter_uses_verified_https_and_read_only_health(monkeypatch):
    calls, options = install_fake_client(
        monkeypatch, [("GET", "/system/resource", FakeResponse(payload={"version": "test"}))]
    )
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.health())

    assert result == {"status": "ok", "mode": "real", "protocol": "rest_https"}
    assert calls == [("GET", "/system/resource")]
    assert options[0]["base_url"] == "https://router.example:443/rest"
    assert options[0]["auth"] == ("lab-app", "unit-test-password")
    assert options[0]["verify"] is True


@pytest.mark.parametrize("host", ["http://router.example", "router/path", ""])
def test_routeros_adapter_rejects_url_schemes_paths_and_empty_hosts(host):
    with pytest.raises(ValueError):
        RouterOSRestAdapter(host, 443, "lab-app", "unit-test-password")


def test_routeros_session_lookup_requires_unique_match(monkeypatch):
    sessions = [
        {".id": "*1", "user": "lab-user", "address": "10.0.0.2", "mac-address": "AA:BB"},
        {".id": "*2", "user": "lab-user", "address": "10.0.0.2", "mac-address": "CC:DD"},
    ]
    calls, _ = install_fake_client(monkeypatch, [("GET", "/ip/hotspot/active", FakeResponse(payload=sessions))])
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.find_active_session("lab-user", "10.0.0.2", None))

    assert result is None
    assert calls == [("GET", "/ip/hotspot/active")]


def test_routeros_revocation_deletes_then_verifies_absence(monkeypatch):
    calls, _ = install_fake_client(
        monkeypatch,
        [
            ("DELETE", "/ip/hotspot/active/*1", FakeResponse(status_code=204)),
            ("GET", "/ip/hotspot/active", FakeResponse(payload=[])),
        ],
    )
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.revoke("*1"))

    assert result.attempted is True
    assert result.confirmed is True
    assert result.detail == "router_revocation_confirmed"
    assert calls == [("DELETE", "/ip/hotspot/active/*1"), ("GET", "/ip/hotspot/active")]


def test_routeros_revocation_does_not_confirm_session_still_active(monkeypatch):
    calls, _ = install_fake_client(
        monkeypatch,
        [
            ("DELETE", "/ip/hotspot/active/*1", FakeResponse(status_code=204)),
            ("GET", "/ip/hotspot/active", FakeResponse(payload=[{".id": "*1"}])),
        ],
    )
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.revoke("*1"))

    assert result.attempted is True
    assert result.confirmed is False
    assert result.detail == "router_session_still_active"


def test_invalid_router_session_reference_sends_no_request(monkeypatch):
    calls, _ = install_fake_client(monkeypatch, [])
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.revoke("../system/user"))

    assert result.attempted is False
    assert result.confirmed is False
    assert calls == []


def test_health_network_failure_is_reported_without_credentials(monkeypatch):
    install_fake_client(monkeypatch, [("GET", "/system/resource", RuntimeError("connection failed"))])
    monkeypatch.setattr(module.settings, "router_mode", "dry_run")
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(safe_health(adapter))

    assert result == {"status": "unavailable", "mode": "dry_run", "error_type": "RuntimeError"}


def test_404_on_revoke_is_confirmed_already_absent(monkeypatch):
    calls, _ = install_fake_client(monkeypatch, [("DELETE", "/ip/hotspot/active/*1", FakeResponse(status_code=404))])
    adapter = RouterOSRestAdapter("router.example", 443, "lab-app", "unit-test-password")

    result = asyncio.run(adapter.revoke("*1"))

    assert result.confirmed is True
    assert result.detail == "router_session_already_absent"
    assert calls == [("DELETE", "/ip/hotspot/active/*1")]
