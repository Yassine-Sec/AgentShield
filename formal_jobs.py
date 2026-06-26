"""Formal verification jobs shared by API and workers."""
from __future__ import annotations

from typing import Optional

from app.core.formal_engine import verify_report
from storage import get_scan_store


async def run_formal_verification_job(scan_id: str, tenant_id: Optional[str] = None) -> None:
    store = get_scan_store()
    report = await store.get_report(scan_id, tenant_id=tenant_id)
    report["formal_verification"] = verify_report(report)
    await store.save_report(scan_id, report)
