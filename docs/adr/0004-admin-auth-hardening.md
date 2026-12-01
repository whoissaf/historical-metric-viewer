# ADR 0004: Admin Authentication Hardening

## Status
Accepted

## Context
Admin endpoints (`POST /api/v1/admin/llm/process`, `POST /api/v1/admin/intelligence/detect-patterns`, `DELETE /api/v1/admin/pain-points/{id}`) require strong authentication. MVP uses single static key; RBAC deferred to Phase 9+.

## Decision
- **Key generation**: `ADMIN_API_KEY` must be ≥32 bytes random. Generate via `openssl rand -hex 32` or `secrets.token_urlsafe(32)`.
- **Startup validation**: App fails to start (hard exit) if `ADMIN_API_KEY` is unset, empty, or <32 bytes. Not a warning — hard fail.
- **Comparison**: Use `secrets.compare_digest()` for constant-time comparison against `X-Admin-Key` header.
- **Rate limiting**: Admin endpoints limited to 10 requests/minute per client IP (via `slowapi` or custom middleware).
- **CORS**: No wildcard CORS on admin routes. Explicit `allow_origins` list only.
- **Audit logging**: All admin actions logged to `admin_audit_log` table (action, endpoint, ip, timestamp, payload_hash, success).

## Consequences
- Prevents accidental deployment without admin key
- Constant-time comparison prevents timing attacks
- Rate limiting mitigates brute-force and DoS
- Audit trail enables forensic analysis
- Clear upgrade path: Phase 9+ adds JWT + RBAC (roles: admin, analyst, viewer) with `ADMIN_API_KEY` as fallback for service-to-service calls