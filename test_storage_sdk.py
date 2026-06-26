"""
Integration test for SDK key + runtime metric storage (json_store backend).
Runs without any external services (no Redis, no PostgreSQL needed).
"""
import sys, asyncio, pathlib, tempfile, os
sys.path.insert(0, '.')

async def main():
    from storage.json_store import JsonScanStore

    # Use a temp dir so tests don't touch real data
    with tempfile.TemporaryDirectory() as tmp:
        store = JsonScanStore(
            index_file=pathlib.Path(tmp) / "index.json",
            reports_dir=pathlib.Path(tmp) / "reports",
        )

        tenant_id = "test_tenant"
        raw_key   = "ash_live_abcdef1234567890abcdef1234567890"
        key_prefix = raw_key[:20]

        # ── 1. Create tenant first (needed for FK in real DB, benign in JSON) ──
        await store.create_tenant({
            "id": tenant_id, "name": "Test Corp", "domain": "test.com",
            "plan": "trial", "status": "active", "kms_key_reference": None,
            "created_at": "2026-06-25T00:00:00Z",
        })
        print("1. Tenant created")

        # ── 2. create_sdk_key ──────────────────────────────────────────────────
        created = await store.create_sdk_key(
            tenant_id=tenant_id,
            name="Production Key",
            raw_key=raw_key,
            key_prefix=key_prefix,
            scopes=["verify"],
        )
        assert "key_hash" not in created, "key_hash must NOT be in response"
        assert created["name"] == "Production Key"
        assert created["is_active"] is True
        assert created["key_prefix"] == key_prefix
        print(f"2. create_sdk_key: OK  id={created['id'][:8]}...")

        # ── 3. list_sdk_keys ───────────────────────────────────────────────────
        keys = await store.list_sdk_keys(tenant_id=tenant_id)
        assert len(keys) == 1
        assert "key_hash" not in keys[0]
        print(f"3. list_sdk_keys: OK  count={len(keys)}")

        # ── 4. validate_sdk_key ────────────────────────────────────────────────
        valid = await store.validate_sdk_key(raw_key)
        assert valid is not None
        assert valid["tenant_id"] == tenant_id
        assert valid["is_active"] is True
        print(f"4. validate_sdk_key: OK  tenant={valid['tenant_id']}")

        # Invalid key should return None
        invalid = await store.validate_sdk_key("ash_live_wrongkey")
        assert invalid is None
        print("5. validate wrong key: OK  returned None")

        # ── 5. revoke_sdk_key ──────────────────────────────────────────────────
        key_id = created["id"]
        revoked = await store.revoke_sdk_key(key_id=key_id, tenant_id=tenant_id)
        assert revoked is True
        print(f"6. revoke_sdk_key: OK")

        # After revoke, validate should return None
        still_valid = await store.validate_sdk_key(raw_key)
        assert still_valid is None
        print("7. validate after revoke: OK  returned None (correct)")

        # ── 6. increment_runtime_metric ────────────────────────────────────────
        for _ in range(5):
            await store.increment_runtime_metric(tenant_id, "my-agent", allowed=True,  latency_ms=1.2)
        for _ in range(2):
            await store.increment_runtime_metric(tenant_id, "my-agent", allowed=False, latency_ms=0.8)
        print("8. increment_runtime_metric: OK  (5 allowed + 2 blocked)")

        # ── 7. get_runtime_metrics ─────────────────────────────────────────────
        metrics = await store.get_runtime_metrics(tenant_id, "my-agent", days=14)
        assert len(metrics) == 1  # only 1 day
        today = metrics[0]
        assert today["allowed_requests"] == 5
        assert today["blocked_requests"] == 2
        assert today["total_requests"] == 7
        assert today["avg_latency_ms"] > 0
        print(f"9. get_runtime_metrics: OK  allowed={today['allowed_requests']} blocked={today['blocked_requests']} total={today['total_requests']} avg_latency={today['avg_latency_ms']:.2f}ms")

    print()
    print("=" * 50)
    print("ALL STORAGE TESTS PASSED")

asyncio.run(main())
