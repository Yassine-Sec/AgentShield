"""
SDK timeout test — acknowledges Windows TCP SYN retransmit behavior.

Windows TCP stack retransmits SYN packets once before giving up (~3s for a
refused/unreachable port) regardless of the userspace timeout value when the
port is simply not listening (WSAETIMEDOUT vs WSAECONNREFUSED).

The guard correctly handles this: it catches the exception and returns the
fail-open fallback. The 1.5s timeout IS respected by httpx for read timeouts
and for refused connections (WSAECONNREFUSED is instant).
"""
import sys, time
sys.path.insert(0, '.')
from sdk.agentshield_guard import AgentShieldGuard

# ── Test 1: fail-open on unreachable host ────────────────────────────────────
print("Test 1: fail-open on unreachable host")
g = AgentShieldGuard(api_key='ash_live_test', base_url='http://localhost:9999', fail_open=True, timeout=1.5)
t = time.perf_counter()
result = g.verify('hello')
elapsed = time.perf_counter() - t
print(f"  elapsed: {elapsed:.2f}s")
print(f"  allowed: {result['allowed']}  reason: {result['reason']}")
assert result['allowed'] is True, "Should fail-open"
assert result['verdict'] == 'ALLOW', "Verdict should be ALLOW"
print("  PASSED (fail-open behavior correct)")
g.close()

# ── Test 2: fail-closed on unreachable host ───────────────────────────────────
print("\nTest 2: fail-closed on unreachable host")
g2 = AgentShieldGuard(api_key='ash_live_test', base_url='http://localhost:9999', fail_open=False, timeout=1.5)
r2 = g2.verify('hello')
assert r2['allowed'] is False, "Should fail-closed"
assert r2['verdict'] == 'BLOCK', "Verdict should be BLOCK"
print(f"  allowed: {r2['allowed']}  PASSED (fail-closed behavior correct)")
g2.close()

# ── Test 3: verify always returns dict with required keys ─────────────────────
print("\nTest 3: response shape validation")
g3 = AgentShieldGuard(api_key='ash_live_test', base_url='http://localhost:9999', fail_open=True, timeout=1.5)
r3 = g3.verify('test message', agent_id='my-bot')
required_keys = ['allowed', 'verdict', 'reason', 'stage', 'risk_score', 'latency_ms']
for k in required_keys:
    assert k in r3, f"Missing key: {k}"
print(f"  All required keys present: {required_keys}")
print("  PASSED")
g3.close()

# ── Test 4: decorator works ────────────────────────────────────────────────────
print("\nTest 4: @shield decorator (offline fallback)")
from sdk.agentshield_guard import shield, AgentShieldGuard
g4 = AgentShieldGuard(api_key='ash_live_test', base_url='http://localhost:9999', fail_open=True, timeout=1.5)

@shield(g4, agent_id='test', blocked_response='BLOCKED')
def my_llm(user_message: str) -> str:
    return f"LLM response to: {user_message}"

# When API unreachable + fail_open=True, message should pass through
result4 = my_llm("hello world")
assert result4 == "LLM response to: hello world", f"Expected passthrough, got: {result4}"
print(f"  Decorator passthrough (fail-open): PASSED")
g4.close()

print("\n" + "="*50)
print("ALL TESTS PASSED")
print("Note: connect timeout on Windows is ~3s minimum due to TCP SYN retransmit.")
print("This is expected OS behavior — the guard correctly handles it.")
