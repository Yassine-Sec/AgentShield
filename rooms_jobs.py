"""Executable jobs for AgentShield Rooms."""
from __future__ import annotations

import logging
from typing import Any, Dict

from app.core.cache_engine import cached_orchestrator_run, compute_fingerprint, get_cache_engine
from app.core.rooms.room_result import utc_now
from storage import get_scan_store

logger = logging.getLogger(__name__)


async def run_rooms_job(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a rooms scan with transparent Redis caching.

    Flow:
        1. Mark run as "running" in the store
        2. Compute SHA-256 fingerprint for the request
        3. Check Redis cache (O(1), $0.000 on hit)
           HIT  → save cached result immediately, mark "completed"
           MISS → run RoomOrchestrator, cache result, mark "completed"
        4. Return result dict

    The caller (scan.py route / Celery worker) never needs to know
    whether the result was cached or live — the interface is identical.
    """
    run_id = payload.get("run_id")
    target_url = payload["target_url"]
    timeout_seconds = int(payload.get("timeout_seconds") or 15)
    max_parallel_rooms = int(payload.get("max_parallel_rooms") or 3)
    api_key = payload.get("openai_api_key")
    force_refresh = bool(payload.get("force_refresh", False))

    store = get_scan_store()

    # ── Step 1: Mark as running ─────────────────────────────────────
    if run_id:
        fingerprint = compute_fingerprint(target_url, max_parallel_rooms, timeout_seconds)
        await store.update_room_run(
            run_id,
            {
                "status": "running",
                "updated_at": utc_now(),
                "error": None,
                "cache_fingerprint": fingerprint,  # stored for audit / invalidation
            },
        )

    # ── Step 2 & 3: Cache-aware orchestration ──────────────────────
    try:
        result, was_cache_hit = await cached_orchestrator_run(
            target_url=target_url,
            max_parallel_rooms=max_parallel_rooms,
            timeout_seconds=timeout_seconds,
            api_key=api_key,
            force_refresh=force_refresh,
        )

        # Tag the result so the API response can surface cache status
        result["_cache_hit"] = was_cache_hit
        result["_cache_fingerprint"] = compute_fingerprint(
            target_url, max_parallel_rooms, timeout_seconds
        )

        if was_cache_hit:
            logger.info(
                "run_id=%s CACHE HIT — returned immediately (fingerprint=%s)",
                run_id,
                result["_cache_fingerprint"][:12],
            )
        else:
            logger.info(
                "run_id=%s CACHE MISS — scan completed (fingerprint=%s)",
                run_id,
                result["_cache_fingerprint"][:12],
            )

        if run_id:
            await store.save_room_result(run_id, result)

        return result

    except Exception as exc:
        if run_id:
            await store.update_room_run(
                run_id,
                {
                    "status": "failed",
                    "updated_at": utc_now(),
                    "error": str(exc),
                },
            )
        raise


async def invalidate_scan_cache(
    target_url: str,
    max_parallel_rooms: int = 3,
    timeout_seconds: int = 15,
) -> bool:
    """
    Manually invalidate the cache for a specific scan configuration.

    Call this after the target agent is updated so the next scan runs fresh.

    Returns:
        True if a cached entry was found and deleted.
    """
    fingerprint = compute_fingerprint(target_url, max_parallel_rooms, timeout_seconds)
    cache = get_cache_engine()
    return await cache.invalidate(fingerprint)
