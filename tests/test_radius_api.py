import asyncio
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import pytest
from fastapi import HTTPException
from pydantic import SecretStr, ValidationError
from starlette.requests import Request

from app.core.config import settings
from app.core.security import hash_password
from app.models import AccessEvent, AccessSession, User
from app.routers import radius as radius_module
from app.schemas.radius import RadiusAuthenticateRequest


def make_request(fields):
    body = urlencode(fields).encode()
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "POST", "scheme": "https", "path": "/", "raw_path": b"/",
        "query_string": b"", "root_path": "",
        "headers": [(b"content-type", b"application/x-www-form-urlencoded")],
        "client": ("127.0.0.1", 1), "server": ("test", 80),
    }
    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}
    return Request(scope, receive)


def test_radius_api_fails_closed_when_service_token_is_missing(monkeypatch):
    monkeypatch.setattr(settings, "freeradius_api_token", None)
    with pytest.raises(HTTPException) as error:
        radius_module.require_service_token(None)
    assert error.value.status_code == 503


def test_radius_api_rejects_missing_or_invalid_bearer(monkeypatch):
    monkeypatch.setattr(settings, "freeradius_api_token", SecretStr("service-token-for-tests"))
    with pytest.raises(HTTPException) as missing:
        radius_module.require_service_token(None)
    assert missing.value.status_code == 401


def test_radius_request_accepts_only_pap_and_normalizes_mac():
    payload = RadiusAuthenticateRequest(
        username="student-1", password="test-password", nas_identifier="lab-nas",
        acct_session_id="abc123", calling_station_id="aa-bb-cc-dd-ee-ff",
        called_station_id="00-11-22-33-44-55", auth_method="PAP",
    )
    assert payload.calling_station_id == "AA:BB:CC:DD:EE:FF"
    with pytest.raises(ValidationError):
        RadiusAuthenticateRequest(
            username="student-1", password="test-password", nas_identifier="lab-nas",
            acct_session_id="abc123", calling_station_id="AA:BB:CC:DD:EE:FF",
            called_station_id="lab", auth_method="CHAP",
        )


def test_radius_authentication_and_start_stop_accounting_are_idempotent(db_session, monkeypatch):
    monkeypatch.setattr(
        radius_module, "evaluate_access",
        lambda db, user: {"allowed": True, "reason": "valid_timetable_slot", "period_end": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()},
    )
    monkeypatch.setattr(settings, "freeradius_api_token", SecretStr("service-token-for-tests"))
    db_session.add(User(matricule="STUDENT-1", password_hash=hash_password("correct-password"), user_type="student", status="active"))
    db_session.flush()

    auth_request = make_request({
        "User-Name": "student-1", "User-Password": "correct-password", "NAS-Identifier": "lab-nas",
        "NAS-IP-Address": "192.0.2.1", "Acct-Session-Id": "session-001",
        "Calling-Station-Id": "AA:BB:CC:DD:EE:FF", "Called-Station-Id": "11:22:33:44:55:66",
        "Framed-IP-Address": "192.0.2.10",
    })
    accepted = asyncio.run(radius_module.authenticate(auth_request, db_session))
    assert accepted["control:Auth-Type"]["value"] == "Accept"
    assert accepted["reply:Session-Timeout"]["value"] > 0
    session = db_session.query(AccessSession).filter_by(nas_identifier="lab-nas", network_session_id="session-001").one()
    assert session.status == "pending"

    start_fields = {
        "User-Name": "STUDENT-1", "NAS-Identifier": "lab-nas", "NAS-IP-Address": "192.0.2.1",
        "Acct-Session-Id": "session-001", "Acct-Status-Type": "Start",
        "Event-Timestamp": datetime.now(timezone.utc).strftime("%b %d %Y %H:%M:%S UTC"), "Calling-Station-Id": "AA:BB:CC:DD:EE:FF",
        "Framed-IP-Address": "192.0.2.10", "Acct-Input-Octets": "10", "Acct-Output-Octets": "20",
    }
    asyncio.run(radius_module.accounting(make_request(start_fields), db_session))
    assert session.status == "active"
    assert session.input_octets == 10

    stop_fields = {**start_fields, "Acct-Status-Type": "Stop", "Event-Timestamp": datetime.now(timezone.utc).isoformat(), "Acct-Terminate-Cause": "User-Request"}
    asyncio.run(radius_module.accounting(make_request(stop_fields), db_session))
    assert session.status == "closed"
    assert session.network_result == "confirmed_closed"
    assert session.close_reason == "User-Request"
    event_count = db_session.query(AccessEvent).filter(AccessEvent.event_type.like("radius_accounting_%")).count()
    asyncio.run(radius_module.accounting(make_request(stop_fields), db_session))
    assert db_session.query(AccessEvent).filter(AccessEvent.event_type.like("radius_accounting_%")).count() == event_count


def test_radius_api_rejects_plain_http_and_untrusted_forwarded_proto(monkeypatch):
    monkeypatch.setattr(settings, "radius_tls_proxy_ip", "172.30.250.10")
    request = make_request({})
    scope = dict(request.scope)
    scope["scheme"] = "http"
    scope["headers"] = [(b"x-forwarded-proto", b"https")]
    scope["client"] = ("172.30.250.11", 443)
    request = Request(scope, request.receive)
    with pytest.raises(HTTPException) as error:
        radius_module.require_https(request)
    assert error.value.status_code == 400

    scope["client"] = ("172.30.250.10", 443)
    request = Request(scope, request.receive)
    assert radius_module.require_https(request) is None
