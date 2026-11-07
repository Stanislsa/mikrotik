import asyncio

import pytest
from fastapi import HTTPException
from starlette.requests import Request

import app.routers.auth as auth_module
from app.routers.auth import login
from app.routers.common import current_user
from app.models import User
from app.core.security import hash_password
from app.schemas import LoginInput


def make_request(method="GET", session=None, csrf=None):
    headers = []
    if csrf is not None:
        headers.append((b"x-csrf-token", csrf.encode("ascii")))
    return Request({
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": "/api/test",
        "raw_path": b"/api/test",
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("192.0.2.15", 12345),
        "server": ("testserver", 80),
        "session": session if session is not None else {},
    })


def test_safe_request_does_not_require_csrf(db_session):
    user = User(matricule="SAFE-GET", password_hash="unused", user_type="student", status="active")
    db_session.add(user)
    db_session.flush()
    request = make_request("GET", {"user_id": user.id, "session_version": user.session_version})

    assert current_user(request, db_session) is user


def test_unsafe_request_requires_session_bound_csrf_token(db_session):
    user = User(matricule="SAFE-POST", password_hash="unused", user_type="student", status="active")
    db_session.add(user)
    db_session.flush()
    session = {"user_id": user.id, "session_version": user.session_version, "csrf_token": "random-session-token"}

    with pytest.raises(HTTPException) as missing:
        current_user(make_request("POST", session), db_session)
    assert missing.value.status_code == 403

    with pytest.raises(HTTPException) as invalid:
        current_user(make_request("POST", session, "wrong-token"), db_session)
    assert invalid.value.status_code == 403

    assert current_user(make_request("POST", session, "random-session-token"), db_session) is user


def test_revoked_session_version_clears_cookie_data(db_session):
    user = User(matricule="REVOKED", password_hash="unused", user_type="student", status="active", session_version=2)
    db_session.add(user)
    db_session.flush()
    session = {"user_id": user.id, "session_version": 1, "csrf_token": "old-token"}
    request = make_request("GET", session)

    with pytest.raises(HTTPException) as error:
        current_user(request, db_session)
    assert error.value.status_code == 401
    assert request.session == {}


def test_unknown_matricule_checks_dummy_password_hash(db_session, monkeypatch):
    hashes_checked = []

    def capture_verify(password, stored_hash):
        hashes_checked.append(stored_hash)
        return False

    monkeypatch.setattr(auth_module, "verify_password", capture_verify)
    with pytest.raises(HTTPException) as error:
        asyncio.run(login(LoginInput(matricule="UNKNOWN", password="not-a-password"), make_request("POST"), db_session))

    assert error.value.status_code == 401
    assert hashes_checked == [auth_module.DUMMY_PASSWORD_HASH]


def test_login_accepts_valid_credentials_without_claiming_network_access(db_session, monkeypatch):
    monkeypatch.setattr(auth_module, "attempts", {})
    user = User(
        matricule="LOGIN-OK",
        password_hash=hash_password("valid-test-password"),
        user_type="student",
        status="active",
    )
    db_session.add(user)
    db_session.flush()
    request = make_request("POST")

    result = asyncio.run(login(LoginInput(matricule="LOGIN-OK", password="valid-test-password"), request, db_session))

    assert result["user"]["matricule"] == "LOGIN-OK"
    assert result["network"]["status"] == "not_requested"
    assert request.session["user_id"] == user.id


def test_login_rejects_wrong_password_and_inactive_account(db_session, monkeypatch):
    monkeypatch.setattr(auth_module, "attempts", {})
    user = User(
        matricule="LOGIN-DENY",
        password_hash=hash_password("valid-test-password"),
        user_type="student",
        status="active",
    )
    db_session.add(user)
    db_session.flush()

    with pytest.raises(HTTPException) as wrong:
        asyncio.run(login(LoginInput(matricule="LOGIN-DENY", password="wrong-password"), make_request("POST"), db_session))
    assert wrong.value.status_code == 401

    user.status = "inactive"
    db_session.commit()
    with pytest.raises(HTTPException) as inactive:
        asyncio.run(login(LoginInput(matricule="LOGIN-DENY", password="valid-test-password"), make_request("POST"), db_session))
    assert inactive.value.status_code == 401
