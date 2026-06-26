"""
AgentShield API key authentication.

The current implementation loads API keys from environment variables so the
SaaS API can be secured before the PostgreSQL store is wired in. The public
interface is intentionally small and can later be backed by the api_keys table.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from typing import Iterable, List, Optional, Set

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader


API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)
DEFAULT_SCOPES = frozenset({"scans:read", "scans:write"})
DEV_TENANT_ID = "local-dev"


@dataclass(frozen=True)
class AuthPrincipal:
    tenant_id: str
    key_id: str
    scopes: frozenset[str]
    authenticated: bool


@dataclass(frozen=True)
class APIKeyRecord:
    tenant_id: str
    key_id: str
    key_hash: str
    scopes: frozenset[str]


@dataclass(frozen=True)
class AuthConfig:
    enabled: bool
    required: bool
    records: List[APIKeyRecord]
    error: Optional[str] = None

    @property
    def misconfigured(self) -> bool:
        return bool(self.error) or (self.required and not self.records)


def _truthy(value: Optional[str]) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _split_scopes(scope_text: str) -> frozenset[str]:
    scopes = {scope.strip() for scope in scope_text.split("|") if scope.strip()}
    return frozenset(scopes or DEFAULT_SCOPES)


def _parse_key_entries(raw_entries: str) -> List[APIKeyRecord]:
    records: List[APIKeyRecord] = []
    for index, raw_entry in enumerate(raw_entries.split(","), 1):
        entry = raw_entry.strip()
        if not entry:
            continue

        parts = [part.strip() for part in entry.split(":")]
        if len(parts) == 1:
            tenant_id = "default"
            raw_key = parts[0]
            scopes = DEFAULT_SCOPES
        elif len(parts) == 2:
            tenant_id, raw_key = parts
            scopes = DEFAULT_SCOPES
        else:
            tenant_id, raw_key = parts[0], parts[1]
            scopes = _split_scopes(":".join(parts[2:]))

        if not tenant_id or not raw_key:
            raise ValueError(
                "AGENTSHIELD_API_KEYS entries must use key, tenant:key, "
                "or tenant:key:scope1|scope2 format"
            )

        key_hash = _hash_key(raw_key)
        records.append(
            APIKeyRecord(
                tenant_id=tenant_id,
                key_id=key_hash[:12] if len(parts) == 1 else f"{tenant_id}:{key_hash[:12]}",
                key_hash=key_hash,
                scopes=scopes,
            )
        )

    return records


def get_auth_config() -> AuthConfig:
    required = _truthy(os.getenv("AGENTSHIELD_REQUIRE_API_KEY"))
    raw_keys = os.getenv("AGENTSHIELD_API_KEYS", "")
    try:
        records = _parse_key_entries(raw_keys)
    except ValueError as exc:
        return AuthConfig(enabled=True, required=True, records=[], error=str(exc))
    return AuthConfig(enabled=required or bool(records), required=required, records=records)


def auth_mode() -> str:
    config = get_auth_config()
    if config.misconfigured:
        return "misconfigured"
    return "api_key" if config.enabled else "dev_disabled"


def _unauthorized(detail: str = "Missing or invalid API key") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "ApiKey"},
    )


async def require_api_key(api_key: Optional[str] = Security(API_KEY_HEADER)) -> AuthPrincipal:
    config = get_auth_config()

    if config.misconfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API key authentication is misconfigured",
        )

    if not config.enabled:
        return AuthPrincipal(
            tenant_id=DEV_TENANT_ID,
            key_id="dev",
            scopes=frozenset({"*"}),
            authenticated=False,
        )

    if not api_key:
        raise _unauthorized()

    incoming_hash = _hash_key(api_key.strip())
    for record in config.records:
        if hmac.compare_digest(incoming_hash, record.key_hash):
            return AuthPrincipal(
                tenant_id=record.tenant_id,
                key_id=record.key_id,
                scopes=record.scopes,
                authenticated=True,
            )

    raise _unauthorized()


def _has_scope(scopes: Iterable[str], required_scope: str) -> bool:
    scope_set: Set[str] = set(scopes)
    return "*" in scope_set or required_scope in scope_set


def require_scope(required_scope: str):
    async def dependency(principal: AuthPrincipal = Security(require_api_key)) -> AuthPrincipal:
        if not _has_scope(principal.scopes, required_scope):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"API key does not have required scope: {required_scope}",
            )
        return principal

    return dependency
