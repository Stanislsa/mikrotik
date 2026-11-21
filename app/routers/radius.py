"""Private API bridge for FreeRADIUS; lab deployment only."""
import hashlib
import hmac
import json
from urllib.parse import parse_qs
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.config import settings
from app.core.database import get_db
from app.core.security import hash_password, verify_password
from app.models import AccessEvent, AccessSession, User
from app.adapters import router, safe_health, safe_revoke
from app.schemas.radius import (
    RadiusAuthenticateRequest, RadiusAccountingRequest,
)
from app.services.decision_service import evaluate_access

logger = logging.getLogger(__name__)
api = APIRouter(prefix="/api/internal/radius", tags=["internal-radius"], include_in_schema=False)
bearer = HTTPBearer(auto_error=False)
_dummy_hash = hash_password("nonexistent-account-timing-sentinel")


def require_https(request: Request):
    if request.url.scheme == "https":
        return
    client_ip = request.client.host if request.client else ""
    forwarded_https = request.headers.get("x-forwarded-proto", "").lower() == "https"
    if not (
        forwarded_https
        and settings.radius_tls_proxy_ip
        and hmac.compare_digest(client_ip, settings.radius_tls_proxy_ip)
    ):
        raise HTTPException(status_code=400, detail="https_required")


def require_service_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    configured = settings.freeradius_api_token.get_secret_value() if settings.freeradius_api_token else ""
    if not configured:
        raise HTTPException(status_code=503, detail="service_auth_unconfigured")
    supplied = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else ""
    if not hmac.compare_digest(supplied, configured):
        raise HTTPException(status_code=401, detail="service_auth_failed")
    return True



async def _rest_post_fields(request: Request) -> dict:
    """Decode FreeRADIUS rlm_rest body=post without adding multipart dependencies."""
    raw = await request.body()
    if len(raw) > 16384:
        raise HTTPException(status_code=413, detail="radius_request_too_large")
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if content_type == "application/x-www-form-urlencoded":
        try:
            parsed = parse_qs(raw.decode("utf-8", errors="strict"), keep_blank_values=True, max_num_fields=64)
        except (UnicodeDecodeError, ValueError):
            raise HTTPException(status_code=400, detail="invalid_radius_request")
        fields = {key.removeprefix("request."): values[-1] for key, values in parsed.items() if values}
    elif content_type == "application/json":
        try:
            fields = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="invalid_radius_request")
        if not isinstance(fields, dict):
            raise HTTPException(status_code=400, detail="invalid_radius_request")
        # rlm_rest body=json serializes each attribute as {type, value:[...]}.
        unwrapped = {}
        for key, item in fields.items():
            if isinstance(item, dict) and isinstance(item.get("value"), list):
                unwrapped[key.removeprefix("request.")] = item["value"][-1] if item["value"] else None
            else:
                unwrapped[key.removeprefix("request.")] = item
        fields = unwrapped
    else:
        raise HTTPException(status_code=415, detail="unsupported_radius_content_type")
    return fields


def _validate_payload(model, values: dict):
    try:
        return model.model_validate(values)
    except ValidationError:
        raise HTTPException(status_code=422, detail="invalid_radius_request")


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _parse_radius_event_timestamp(value):
    """Accept ISO-8601 and FreeRADIUS 3.2 body=post date values."""
    if not isinstance(value, str):
        return value
    raw = value.strip()
    if raw.isdigit():
        return datetime.fromtimestamp(int(raw), tz=timezone.utc)
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        pass
    for zone in ("UTC", "GMT"):
        suffix = f" {zone}"
        if raw.endswith(suffix):
            parsed = datetime.strptime(raw[:-len(suffix)], "%b %d %Y %H:%M:%S")
            return parsed.replace(tzinfo=timezone.utc)
    return value


@api.post("/authenticate")
async def authenticate(request: Request, db: Session = Depends(get_db)):
    require_https(request)
    fields = await _rest_post_fields(request)
    values = {
        "username": fields.get("User-Name", fields.get("username")),
        "password": fields.get("User-Password", fields.get("password")),
        "nas_identifier": fields.get("NAS-Identifier", fields.get("nas_identifier")),
        "nas_ip_address": fields.get("NAS-IP-Address", fields.get("nas_ip_address")),
        "acct_session_id": fields.get("Acct-Session-Id", fields.get("acct_session_id")),
        "calling_station_id": fields.get("Calling-Station-Id", fields.get("calling_station_id")),
        "called_station_id": fields.get("Called-Station-Id", fields.get("called_station_id")),
        "framed_ip_address": fields.get("Framed-IP-Address", fields.get("framed_ip_address")),
        "auth_method": "PAP",
    }
    payload = _validate_payload(RadiusAuthenticateRequest, values)
    username = payload.username.strip()
    user = db.query(User).filter(func.lower(User.matricule) == username.casefold()).first()
    password = payload.password.get_secret_value()
    valid = verify_password(password, user.password_hash) if user else verify_password(password, _dummy_hash)
    if not user or not valid or user.status != "active":
        logger.info("radius_auth_denied reason=invalid_credentials_or_inactive")
        raise HTTPException(status_code=401, detail="access_denied")

    decision = evaluate_access(db, user)
    if not decision.get("allowed"):
        logger.info("radius_auth_denied reason=policy_denied user_id=%s", user.id)
        raise HTTPException(status_code=401, detail="access_denied")
    try:
        expires_at = datetime.fromisoformat(decision["period_end"])
        expires_at = _utc(expires_at)
        timeout = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=503, detail="policy_expiry_unavailable")
    if timeout < 1:
        raise HTTPException(status_code=401, detail="access_denied")

    nas = payload.nas_identifier
    network_id = payload.acct_session_id
    session = db.query(AccessSession).filter_by(nas_identifier=nas, network_session_id=network_id).first()
    if session and (session.user_id != user.id or session.status not in {"pending", "active"}):
        raise HTTPException(status_code=401, detail="access_denied")
    if not session:
        session = AccessSession(
            user_id=user.id, status="pending", decision="allow",
            network_result="awaiting_accounting", nas_identifier=nas,
            nas_ip_address=str(payload.nas_ip_address) if payload.nas_ip_address else None,
            network_session_id=network_id, client_ip=str(payload.framed_ip_address) if payload.framed_ip_address else None,
            mac_address=payload.calling_station_id, expires_at=expires_at,
            close_reason="",
        )
        db.add(session)
        db.flush()
        db.add(AccessEvent(
            user_id=user.id, session_id=session.id, event_type="radius_authentication",
            result="allowed", reason=decision.get("reason", "policy_allowed")[:200],
        ))
    else:
        session.expires_at = expires_at
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=503, detail="session_registration_conflict")

    # rlm_rest decodes these values into the FreeRADIUS control and reply lists.
    return {
        "control:Auth-Type": {"op": ":=", "value": "Accept"},
        "reply:Session-Timeout": {"op": ":=", "value": timeout},
    }

@api.post("/accounting", status_code=204, dependencies=[Depends(require_service_token)])
async def accounting(request: Request, db: Session = Depends(get_db)):
    require_https(request)
    fields = await _rest_post_fields(request)
    def number(name, fallback=None):
        value = fields.get(name, fallback)
        if value in (None, ""):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail="invalid_radius_request")
    input_octets = number("Acct-Input-Octets", fields.get("input_octets"))
    output_octets = number("Acct-Output-Octets", fields.get("output_octets"))
    input_words = number("Acct-Input-Gigawords", 0) or 0
    output_words = number("Acct-Output-Gigawords", 0) or 0
    values = {
        "username": fields.get("User-Name", fields.get("username")),
        "nas_identifier": fields.get("NAS-Identifier", fields.get("nas_identifier")),
        "nas_ip_address": fields.get("NAS-IP-Address", fields.get("nas_ip_address")),
        "acct_session_id": fields.get("Acct-Session-Id", fields.get("acct_session_id")),
        "acct_status_type": fields.get("Acct-Status-Type", fields.get("acct_status_type")),
        "event_timestamp": _parse_radius_event_timestamp(
            fields.get("Event-Timestamp", fields.get("event_timestamp"))
        ),
        "acct_session_time": number("Acct-Session-Time", fields.get("acct_session_time")),
        "framed_ip_address": fields.get("Framed-IP-Address", fields.get("framed_ip_address")),
        "calling_station_id": fields.get("Calling-Station-Id", fields.get("calling_station_id")),
        "input_octets": input_octets + input_words * (2**32) if input_octets is not None else None,
        "output_octets": output_octets + output_words * (2**32) if output_octets is not None else None,
        "acct_terminate_cause": fields.get("Acct-Terminate-Cause", fields.get("acct_terminate_cause")),
    }
    payload = _validate_payload(RadiusAccountingRequest, values)
    canonical = payload.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if db.query(AccessEvent.id).filter_by(correlation_id=digest).first():
        return Response(status_code=204)

    session = db.query(AccessSession).filter_by(
        nas_identifier=payload.nas_identifier, network_session_id=payload.acct_session_id
    ).first()
    if not session or session.user.matricule.casefold() != payload.username.casefold():
        db.add(AccessEvent(
            event_type="radius_accounting_orphan", result="ignored",
            reason="unknown_session_or_user_mismatch", correlation_id=digest,
        ))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
        return Response(status_code=204)

    event_time = _utc(payload.event_timestamp)
    terminal = session.status in {"closed", "revoked", "expired"}
    if payload.acct_status_type == "Start" and session.status == "pending":
        session.status = "active"
        session.started_at = event_time
        session.network_result = "confirmed"
        if hasattr(router, "find_active_session"):
            try:
                session.router_ref = await router.find_active_session(
                    session.user.matricule, session.client_ip, session.mac_address
                )
            except Exception as error:
                logger.warning("radius_router_session_lookup_failed error_type=%s", type(error).__name__)
    elif payload.acct_status_type == "Interim-Update" and session.status == "active":
        session.network_result = "confirmed"
    elif payload.acct_status_type == "Stop" and not terminal:
        session.status = "closed"
        session.ended_at = event_time
        session.network_result = "confirmed_closed"
        session.close_reason = (payload.acct_terminate_cause or "radius_accounting_stop")[:200]

    session.nas_ip_address = str(payload.nas_ip_address) if payload.nas_ip_address else session.nas_ip_address
    session.client_ip = str(payload.framed_ip_address) if payload.framed_ip_address else session.client_ip
    session.mac_address = payload.calling_station_id or session.mac_address
    if payload.input_octets is not None:
        session.input_octets = max(session.input_octets or 0, payload.input_octets)
    if payload.output_octets is not None:
        session.output_octets = max(session.output_octets or 0, payload.output_octets)
    if payload.acct_session_time is not None:
        session.accounting_session_time = max(session.accounting_session_time or 0, payload.acct_session_time)
    session.acct_terminate_cause = payload.acct_terminate_cause or session.acct_terminate_cause
    session.last_accounting_at = event_time
    db.add(AccessEvent(
        user_id=session.user_id, session_id=session.id, event_type="radius_accounting_" + payload.acct_status_type.lower(),
        result=session.status, reason="accounting_received", correlation_id=digest,
    ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return Response(status_code=204)

@api.get("/health", dependencies=[Depends(require_service_token)])
async def radius_health(request: Request):
    require_https(request)
    return {"status": "ok", "router": await safe_health(router)}


@api.get("/sessions/{nas_identifier}/{acct_session_id}", dependencies=[Depends(require_service_token)])
def get_radius_session(nas_identifier: str, acct_session_id: str, request: Request, db: Session = Depends(get_db)):
    require_https(request)
    session = db.query(AccessSession).filter_by(
        nas_identifier=nas_identifier, network_session_id=acct_session_id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="session_not_found")
    return {
        "session_id": session.id, "username": session.user.matricule,
        "nas_identifier": session.nas_identifier, "acct_session_id": session.network_session_id,
        "status": session.status, "started_at": session.started_at, "ended_at": session.ended_at,
        "expires_at": session.expires_at, "client_ip": session.client_ip,
        "mac_address": session.mac_address, "input_octets": session.input_octets,
        "output_octets": session.output_octets, "close_reason": session.close_reason,
    }


@api.post("/sessions/{nas_identifier}/{acct_session_id}/revoke", dependencies=[Depends(require_service_token)])
async def revoke_radius_session(nas_identifier: str, acct_session_id: str, request: Request, db: Session = Depends(get_db)):
    require_https(request)
    session = db.query(AccessSession).filter_by(
        nas_identifier=nas_identifier, network_session_id=acct_session_id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="session_not_found")
    if session.status in {"revoked", "closed", "expired"}:
        return {"status": session.status, "confirmed": True}
    session.status = "revoke_pending"
    session.network_result = "unconfirmed"
    session.close_reason = "administrative_revocation_pending"
    result = await safe_revoke(router, session.router_ref)
    if result.confirmed:
        session.status = "revoked"
        session.ended_at = datetime.now(timezone.utc)
        session.network_result = "confirmed_closed"
        session.close_reason = "administrative_revocation"
    db.add(AccessEvent(
        user_id=session.user_id, session_id=session.id, event_type="session_security_revocation",
        result=session.status, reason=result.detail[:200],
    ))
    db.commit()
    return {"status": session.status, "confirmed": result.confirmed}
