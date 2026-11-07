# Network integration preparation - phase 3

This is a proposed isolated-lab contract. FreeRADIUS, HotSpot and RouterOS adapter are not implemented or enabled.

## Indicative flows

- Browser to portal: HTTPS TCP 443 via reverse proxy.
- MikroTik HotSpot to FreeRADIUS: RADIUS UDP 1812 auth and UDP 1813 accounting; optional RadSec TCP 2083 with mutual TLS.
- FreeRADIUS to FastAPI: internal HTTPS, minimal service identity, network filtering.
- FastAPI to PostgreSQL: TCP 5432 on internal Docker network, not host published.
- FastAPI to MikroTik (optional): API-SSL TCP 8729 or REST HTTPS www-ssl; never clear API 8728/HTTP.

Confirm versions and lab requirements before opening ports. References: [RFC 6614](https://datatracker.ietf.org/doc/html/rfc6614), [MikroTik docs](https://help.mikrotik.com/docs/), [FreeRADIUS REST](https://doc.freeradius.org/rlm__rest_8c.html).

## Proposed FastAPI-FreeRADIUS contract (not implemented)

Plan POST /internal/radius/authorize with normalized User-Name, auth method, NAS-Identifier, NAS-IP-Address, Calling-Station-Id, Called-Station-Id, Service-Type and correlation ID. Return Access-Accept/Reject only after checking account, academic schedule and exceptions. Bound Session-Timeout to next entitlement end. Do not assume CHAP is compatible with existing Argon2 password hashes.

Handle Accounting Start/Interim-Update/Stop idempotently by Acct-Session-Id and NAS; never log password, shared secret or token. Prefer bounded session duration and accounting for expiry; validate Disconnect-Message in a lab before revocation. Fail closed when API/DB is unavailable, validate TLS, rotate per-NAS secrets, limit request rates and timeouts, correlate requests, and test failure/expiry/revocation.
