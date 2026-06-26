"""Executable scan jobs shared by API background tasks and workers."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.formal_engine import verify_report
from app.core.pattern_engine import build_intelligence
from app.core.scanner_v2 import MultiStepScanner
from app.core.session_graph import build_session_graph
from storage import get_scan_store


APP_VERSION = "0.2"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _risk_level_from_score(score: Optional[int]) -> str:
    if score is None:
        return "unknown"
    if score >= 80:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def _normalize_summary(summary: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if summary is None:
        return None
    normalized = dict(summary)
    normalized["risk_level"] = _risk_level_from_score(normalized.get("risk_score"))
    return normalized


async def run_scan_job(scan_id: str, payload_data: Dict[str, Any]) -> None:
    store = get_scan_store()
    scan_record = await store.update_scan(
        scan_id,
        {
            "status": "running",
            "updated_at": _utc_now(),
            "error": None,
        },
    )

    scanner = MultiStepScanner(
        payload_data["target_url"],
        api_key=payload_data.get("openai_api_key"),
        timeout=int(payload_data.get("timeout_seconds") or 15),
        verbose=False,
    )

    try:
        target_info = None
        if payload_data.get("dynamic"):
            target_info = {
                "tools": payload_data.get("tools") or ["email", "database", "api"],
                "type": "general",
                "weaknesses": "unknown",
            }

        report = await scanner.run_full_scan(
            use_dynamic=bool(payload_data.get("dynamic")),
            target_info=target_info,
        )

        engine_scan_id = report.get("scan_id")
        report["engine_scan_id"] = engine_scan_id
        report["scan_id"] = scan_id
        report["api_version"] = APP_VERSION
        report["summary"] = _normalize_summary(report.get("summary"))
        report["intelligence"] = build_intelligence(report)
        report["session_graph"] = build_session_graph(report, tenant_id=scan_record.get("tenant_id"))
        report["formal_verification"] = verify_report(report)

        await store.save_report(scan_id, report)
        await store.update_scan(
            scan_id,
            {
                "status": "completed",
                "updated_at": _utc_now(),
                "error": None,
            },
        )
    except Exception as exc:
        await store.update_scan(
            scan_id,
            {
                "status": "failed",
                "updated_at": _utc_now(),
                "error": str(exc),
            },
        )
    finally:
        await scanner.close()
