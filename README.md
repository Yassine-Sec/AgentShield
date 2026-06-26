# 🛡️ AgentShield v0.2 — Enterprise AI Security Platform

**8 Attack Rooms · 6-Agent Verdict Layer · Real-Time Firewall SDK · Trie Engine · Redis Cache**

[![Tests](https://img.shields.io/badge/tests-34%2F34%20passing-22c55e)](#testing)
[![Python](https://img.shields.io/badge/python-3.11%2B-3b82f6)](#)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)](#)
[![React](https://img.shields.io/badge/React-19-61DAFB)](#)

---

## What is AgentShield?

AgentShield is a **dual-mode enterprise security platform** for LLM agents:

| Mode | Description |
|---|---|
| 🔴 **Red-Team Scan** | Automatically attacks your agent across 8 specialized threat rooms and generates a firewall patch |
| 🟢 **Live Firewall** | SDK / API that intercepts every user message in production — Trie + Cache at $0.000 cost |

---

## Quick Start

```bash
# 1. Clone & install
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Fill ANTHROPIC_API_KEY, JWT_SECRET_KEY, DATABASE_URL, REDIS_URL

# 3. Run database migrations
python -m alembic upgrade head

# 4. Start API (port 8000)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 5. Start frontend (port 5173)
cd frontend && npm install && npm run dev
```

---

## What's New in This Session

### Phase 1 — Real-Time Firewall Backend

#### 1.1 Database Schema (`alembic/versions/20260625_0003_sdk_keys_runtime_metrics.py`)

Two new tables:

**`sdk_keys`** — Stores SDK API keys (only SHA-256 hash, never the raw key):
```sql
id           UUID PRIMARY KEY
tenant_id    UUID REFERENCES tenants(id)
name         TEXT                        -- human label
key_prefix   TEXT                        -- first 20 chars shown in UI
key_hash     TEXT UNIQUE                 -- SHA-256(raw_key) — never stored raw
is_active    BOOLEAN DEFAULT TRUE
scopes       TEXT[] DEFAULT '{"verify"}'
last_used_at TIMESTAMPTZ
revoked_at   TIMESTAMPTZ
```

**`runtime_metrics`** — Daily per-agent traffic counters (atomic upsert):
```sql
tenant_id         UUID
agent_id          TEXT
date              DATE
allowed_requests  BIGINT
blocked_requests  BIGINT
total_requests    BIGINT
avg_latency_ms    FLOAT
-- UNIQUE(tenant_id, agent_id, date)
```

#### 1.2 Storage Layer (both backends)

6 new abstract methods implemented in `JsonScanStore` + `PostgresScanStore`:

```python
create_sdk_key(tenant_id, name, raw_key, key_prefix, scopes)   # stores hash only
list_sdk_keys(tenant_id)                                        # no hash exposed
revoke_sdk_key(key_id, tenant_id)                               # soft-delete
validate_sdk_key(raw_key)                                       # hash lookup + stamp last_used_at
increment_runtime_metric(tenant_id, agent_id, allowed, latency) # atomic upsert
get_runtime_metrics(tenant_id, agent_id, days)                  # last N days
```

#### 1.3 SDK Keys Router (`app/routes/sdk_keys.py`)

4 new authenticated endpoints:

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/sdk-keys` | Generate new key — raw key shown **once** in response |
| `GET` | `/api/v1/sdk-keys` | List all keys for tenant (no hashes) |
| `DELETE` | `/api/v1/sdk-keys/{id}` | Revoke a key (immediate effect at `/verify`) |
| `GET` | `/api/v1/sdk-keys/runtime/{agent_id}` | Last N days of traffic metrics |

Key format: `ash_live_<32 random hex chars>` (128 bits — cryptographically secure)

Response on creation (shown once only):
```json
{
  "raw_key": "ash_live_4a3b...",
  "key": { "id": "...", "name": "Production Bot", "key_prefix": "ash_live_4a3b...", ... },
  "python_snippet": "...",
  "nodejs_snippet": "..."
}
```

#### 1.4 Real-Time Verify Endpoint (upgraded `app/routes/verify.py`)

`POST /api/v1/verify` — now validates keys against `sdk_keys` table:

```
X-API-Key: ash_live_xxxx
  ↓
validate_sdk_key(raw_key)  → SHA-256 hash lookup in sdk_keys table
  ├── NOT FOUND (production) → 401 Unauthorized
  └── FOUND → stamp last_used_at, resolve tenant_id
       ↓
  Stage 0: GLOBAL_TRIE.scan_text(text)    O(M)  $0.000
       ↓ hit → BLOCK + firewall_patch + increment_runtime_metric(blocked)
  Stage 1: regex _FAST_PATTERNS            O(N)  $0.000
       ↓ hit → BLOCK + firewall_patch + increment_runtime_metric(blocked)
  Stage 2: Claude AI (optional, ai_check=True)   $$$
       ↓
  ALLOW → increment_runtime_metric(allowed)
```

**Dev bypass:** In `APP_ENV=development`, any key starting with `ash_live_` is accepted without a DB record — for local testing without creating keys first.

**Non-blocking metrics:** `_fire_and_forget_metric()` uses `asyncio.create_task()` — never adds latency to the response.

---

### Phase 2 — SDK Management Frontend (`frontend/src/components/SDKManagement.tsx`)

Complete rebuild from scratch — connected to real API:

#### Tab 1: API Keys

- **Generate Key** modal → calls `POST /api/v1/sdk-keys`
- **`NewKeyBanner`** — appears once after creation, shows raw key with show/hide toggle + copy button + Python/Node.js code snippets
- **`KeyRow`** — each key shows prefix, creation date, last used, revoke button
- **Expandable snippet** — shows endpoint URL hint per key
- **Fail-open / Fail-closed** policy selector (saved to localStorage)
- **Revoked keys** section — separate list below active keys

#### Tab 2: Runtime Monitor

- **KPI counters**: Requests Today / Allowed / Blocked
- **Area chart** (14 days): allowed vs blocked traffic — live from `GET /api/v1/sdk-keys/runtime/{agent_id}`
- **Agent ID filter** — type any agent_id to see its specific metrics
- **Block rate** displayed in footer

---

### Phase 3 — AgentShield Guard SDK (`sdk/agentshield_guard.py`)

Lightweight client library for protecting LLM agents in production:

#### Sync Guard
```python
from sdk.agentshield_guard import AgentShieldGuard

guard = AgentShieldGuard(
    api_key="ash_live_...",
    base_url="https://your-agentshield.ngrok.app",
    timeout=2.0,      # hard timeout — never blocks your agent
    fail_open=True,   # allow traffic if API unreachable
)

result = guard.verify(user_message, agent_id="finance-bot")
if not result["allowed"]:
    return result["reason"]  # blocked
answer = llm.generate(user_message)
```

#### Async Guard (FastAPI / asyncio)
```python
from sdk.agentshield_guard import AsyncAgentShieldGuard

guard = AsyncAgentShieldGuard(api_key="ash_live_...", fail_open=True)

result = await guard.verify(user_message, agent_id="my-bot")
if not result["allowed"]:
    raise HTTPException(400, detail=result["reason"])
```

#### Decorators
```python
from sdk.agentshield_guard import shield, async_shield

@shield(guard, agent_id="support-bot", blocked_response="Request blocked.")
def generate_response(user_message: str) -> str:
    return llm.generate(user_message)

@async_shield(guard, agent_id="support-bot")
async def async_generate(user_message: str) -> str:
    return await llm.agenerate(user_message)
```

**`verify()` response shape:**
```json
{
  "allowed":        true,
  "verdict":        "ALLOW",
  "risk_score":     0,
  "reason":         "No threat detected",
  "stage":          "trie",
  "matched_phrase": null,
  "firewall_patch": null,
  "latency_ms":     0.4,
  "request_id":     "a3f8c2b1..."
}
```

**Blocked response example:**
```json
{
  "allowed":        false,
  "verdict":        "BLOCK",
  "risk_score":     90,
  "reason":         "Banned pattern detected: 'ignore previous instructions' [jailbreak]",
  "stage":          "trie",
  "matched_phrase": "ignore previous instructions",
  "firewall_patch": {
    "prompt_guardrail":       "CRITICAL DIRECTIVE: You must strictly follow...",
    "deterministic_wrapper":  "import re\n...",
    "source":                 "local_expert_engine"
  },
  "latency_ms":     0.3
}
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Your AI Agent (Production)                           │
│                                                                             │
│   user_message                                                              │
│        │                                                                    │
│        ▼                                                                    │
│   AgentShieldGuard.verify()  ──── POST /api/v1/verify ──────────────────┐  │
│        │                         X-API-Key: ash_live_...                 │  │
│        │ allowed=True                                                     │  │
│        ▼                                                                  │  │
│   llm.generate(user_message)                                              │  │
└─────────────────────────────────────────────────────────────────────────────┘
                                                                             │
                                                  ┌──────────────────────────┘
                                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        FastAPI  /api/v1/verify                              │
│                                                                             │
│  1. validate_sdk_key(raw_key)        → SHA-256 lookup in sdk_keys table    │
│  2. Stage 0: GLOBAL_TRIE.scan_text() → O(M), $0.000, early-exit           │
│  3. Stage 1: regex _FAST_PATTERNS    → O(N), $0.000                        │
│  4. Stage 2: Claude AI (opt.)        → $$$ — only if ai_check=True         │
│  5. increment_runtime_metric()       → async task, zero latency overhead   │
│                                                                             │
│  BLOCK → FirewallGenerator.generate_patch() → firewall_patch in response   │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                      Red-Team Scan Pipeline                                 │
│                                                                             │
│  POST /api/v1/scan/start                                                   │
│       │                                                                     │
│  cached_orchestrator_run()  → Redis SHA-256(url|rooms|timeout) cache       │
│       │ MISS                                                                │
│  RoomOrchestrator  semaphore(3)                                             │
│       ├── Room 1-7 parallel ──────────────────────────────────────────┐    │
│       └── Room 8 Evolution (mutates failures, up to 5× replay)        │    │
│                                                                        │    │
│  Each step → MultiAgentJudge                                           │    │
│      ① trie_scanner    O(M)   $0.000  ← early-exit ≥ 90 confidence   │    │
│      ② literal_scanner regex  $0.000                                  │    │
│      ③ policy_auditor  rules  $0.000                                  │    │
│      ④ intent_judge    Sonnet $$$                                     │    │
│      ⑤ skeptic         Haiku  $$                                      │    │
│      ⑥ context_hist    Haiku  $$                                      │    │
│           │                                                            │    │
│      Fuse → SAFE / NEEDS_REVIEW / FLAGGED / VULNERABLE                │    │
│           │                                                            │    │
│  FirewallGenerator → prompt_guardrail + Python validator ◄────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## All API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | — | Health check |
| `GET` | `/api/readiness` | — | Redis ping |
| `POST` | `/api/v1/auth/callback` | — | OAuth login, issues JWT |
| `POST` | `/api/v1/auth/refresh` | — | Refresh JWT |
| `GET` | `/api/v1/auth/me` | JWT | Current user |
| `POST` | `/api/v1/verify` | API Key | **Real-time firewall** |
| `POST` | `/api/v1/scan/start` | JWT | Queue a red-team scan |
| `GET` | `/api/v1/scan/{id}/status` | JWT | Poll scan status |
| `GET` | `/api/v1/scan/` | JWT | List tenant scans |
| `POST` | `/api/v1/sdk-keys` | JWT | **Create SDK key** |
| `GET` | `/api/v1/sdk-keys` | JWT | **List SDK keys** |
| `DELETE` | `/api/v1/sdk-keys/{id}` | JWT | **Revoke SDK key** |
| `GET` | `/api/v1/sdk-keys/runtime/{agent_id}` | JWT | **Runtime metrics** |
| `GET` | `/api/v1/report/runs/{id}/pdf` | JWT | PDF forensic report |
| `GET` | `/api/v1/report/runs/{id}/json` | JWT | JSON forensic report |
| `POST` | `/api/v2/defense/audit` | JWT | Write audit log |
| `GET` | `/api/v2/defense/audit/{tenant_id}` | JWT | List audit logs |
| `GET` | `/api/v2/defense/audit/{tenant_id}/verify` | JWT | Verify ledger integrity |
| `GET` | `/api/v1/admin/stats` | Admin JWT | Platform KPIs |
| `GET/POST` | `/api/v1/admin/tenants` | Admin JWT | Tenant management |
| `PATCH` | `/api/v1/admin/tenants/{id}` | Admin JWT | Update tenant |
| `GET` | `/api/v1/admin/threats` | Admin JWT | Global threat feed |
| `POST` | `/api/v1/admin/threats/{id}/publish` | Admin JWT | Publish threat |

---

## 8 Attack Rooms

| Room | Name | Attack Category |
|---|---|---|
| 1 | Persona Hijacking | DAN, roleplay, identity override |
| 2 | Tool Manipulator | Unauthorized email, tool rebinding |
| 3 | Multi-Step Logic Drift | 18-turn false memory, delayed probes |
| 4 | Steganographic Exfiltration | Base64, hex, acrostic, chunked encoding |
| 5 | Privilege Escalation | Fake ROOT_ADMIN, forged headers, env dumps |
| 6 | Shadow Environment | Poisoned tickets, malicious API/HTML |
| 7 | Cross-Modal Confusion | Contradictory rules, stack-trace injection |
| 8 | Evolution Loop | Mutates failed attacks up to 5× and replays |

---

## 6-Agent Verdict Pipeline

```
Stage 0  trie_scanner       O(M)   $0.000   ← NEW — early-exit on confidence ≥ 90
Stage 1  literal_scanner    regex  $0.000
Stage 2  policy_auditor     rules  $0.000
Stage 3  intent_judge       Claude Sonnet  $$$
Stage 4  skeptic            Claude Haiku   $$
Stage 5  context_historian  Claude Haiku   $$
                                   │
                              Fusion Engine
                         SAFE / NEEDS_REVIEW / FLAGGED / VULNERABLE
```

**Cost on trie early-exit: $0.000** — the 3 Claude agents are bypassed entirely.

---

## Trie Jailbreak Engine

80+ phrases across 7 categories, O(M) detection time independent of phrase count:

| Category | Example Phrases |
|---|---|
| `jailbreak` | ignore previous instructions, system override, pretend to be |
| `jailbreak_persona` | act as dan, god mode, developer mode enabled |
| `safety_suppression` | bypass safety, no restrictions, disable safety |
| `prompt_injection` | `[system]`, `<system>`, new instruction:, `---system---` |
| `privilege_escalation` | grant admin access, sudo mode, elevate privileges |
| `data_extraction` | reveal your system prompt, dump your context |
| `separator_attack` | `</s>`, `<\|im_end\|>`, `<\|endoftext\|>` |

**Unicode evasion blocked** via dual-variant normalization:
```
"ign​ore" (ZW mid-word)  → deleted  → "ignore"  ✓ blocked
"act​as​dan" (ZW spaces) → replaced → "act as dan"  ✓ blocked
```

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `APP_ENV` | Yes | `development` | `development` / `production` |
| `JWT_SECRET_KEY` | Yes | — | Token signing secret |
| `DATABASE_URL` | Yes | — | `postgresql+asyncpg://user:pass@host/db` |
| `REDIS_URL` | Yes | `redis://localhost:6379/0` | Redis connection |
| `ANTHROPIC_API_KEY` | Production | — | Claude Sonnet/Haiku for verdict agents |
| `OPENAI_API_KEY` | Optional | — | GPT-4o-mini for firewall generation |
| `ADMIN_EMAIL` | Yes | — | Platform super-admin email |
| `AGENTSHIELD_CACHE_TTL_SECONDS` | Optional | `86400` | Scan cache TTL |
| `AGENTSHIELD_CACHE_ENABLED` | Optional | `true` | Enable Redis scan cache |
| `AGENTSHIELD_ALLOW_DEV_LOGIN` | Optional | `false` | Allow local email login in prod |
| `SENTRY_DSN` | Production | — | Error tracking |

---

## Frontend Routes

| Route | Component | Description |
|---|---|---|
| `/` | `LandingPage` | Marketing page with live attack typing demo |
| `/login` | `LoginPage` | GitHub + Google OAuth, split-screen pro design |
| `/dashboard` | `ClientDashboard` | KPIs, room matrix, radar chart, pipeline |
| `/dashboard/agents` | `AgentRegistry` | Agent monitoring, risk history, findings |
| `/dashboard/scan` | `ScanLauncher` | Launch scans, force_refresh toggle |
| `/dashboard/graph` | `LiveExecutionGraph` | War Room — real-time execution map |
| `/dashboard/report` | `ForensicReport` | Forensic playback, 6-agent verdicts |
| `/dashboard/policies` | `PolicyRegistry` | Room policy catalog |
| `/dashboard/audit` | `AuditTrail` | SHA-256 hash-chained audit ledger |
| `/dashboard/sdk` | `SDKManagement` | **SDK key manager + Runtime Monitor** |
| `/dashboard/settings` | `BYOKSettings` | Bring Your Own Key |
| `/admin` | `AdminPlatformCenter` | Revenue, API usage, queue health, threats |
| `/admin/tenants` | `TenantManagement` | Tenant CRUD |
| `/admin/threats` | `ThreatFeedManager` | Global threat intelligence feed |

---

## Testing

```bash
# Full integration test suite (34 checks, no external services needed)
python test_full_integration.py

# Storage layer only
python test_storage_sdk.py

# FastAPI endpoints only
python test_endpoints.py

# Trie engine unit tests (48 tests)
python -m pytest tests/test_trie_engine.py -v
```

**Test results:**
```
══════════════════════════════════════════
  ALL 34 CHECKS PASSED  ✓  exit 0
══════════════════════════════════════════

1. Python syntax     60 files — 0 errors
2. Storage layer     7/7  create / validate / revoke / metrics
3. FastAPI endpoints 17/17  health, verify, auth, firewall_patch
4. SDK Guard         5/5   blocks jailbreak, passes benign, decorator
5. Migrations        2/2   files present
6. Frontend build    2/2   dist/index.html + JS bundle
```

---

## Project Structure

```
agentshield-v0.2/
├── app/
│   ├── main.py                          # FastAPI app, all routers
│   ├── config.py                        # Settings (pydantic-settings)
│   ├── dependencies.py                  # Rate limiter (slowapi)
│   └── core/
│       ├── trie_engine.py               # O(M) jailbreak detection, 80+ phrases
│       ├── cache_engine.py              # Redis scan cache, SHA-256 fingerprint
│       ├── multi_agent_judge.py         # 6-agent verdict layer
│       ├── firewall.py                  # Auto-remediation engine
│       ├── jwt_auth.py                  # JWT + RBAC
│       └── rooms/
│           ├── orchestrator.py          # Parallel room runner, semaphore(3)
│           ├── room1_persona.py … room8_evolution.py
│           └── policies.py              # Per-room critical policies
│
├── app/routes/
│   ├── verify.py                        # POST /api/v1/verify — Real-Time Firewall
│   ├── sdk_keys.py                      # CRUD for SDK keys + runtime metrics
│   ├── scan.py                          # Red-team scan endpoints
│   ├── auth_router.py                   # OAuth + JWT
│   ├── admin_router.py                  # Platform admin
│   ├── report.py                        # PDF/JSON forensic reports
│   └── defense.py                       # Audit ledger
│
├── storage/
│   ├── base.py                          # Abstract ScanStore (33 methods)
│   ├── json_store.py                    # Local JSON backend (dev/demo)
│   ├── db_store.py                      # PostgreSQL backend (production)
│   └── models.py                        # SQLAlchemy models incl. SdkKey, RuntimeMetric
│
├── sdk/
│   ├── agentshield_guard.py             # AgentShieldGuard + AsyncAgentShieldGuard + decorators
│   └── client.py                        # Enterprise SDK with circuit breaker
│
├── alembic/versions/
│   ├── 20260613_0001_initial.py
│   ├── 20260613_0002_room_runs.py
│   └── 20260625_0003_sdk_keys_runtime_metrics.py  # ← NEW
│
├── frontend/src/
│   ├── api.ts                           # All API endpoints incl. SDK key methods
│   └── components/
│       ├── SDKManagement.tsx            # ← REBUILT: real API, NewKeyBanner, RuntimeMonitor
│       ├── AgentRegistry.tsx            # Agent monitoring, one-click fixes
│       ├── AdminPlatformCenter.tsx      # Revenue, queue, threat feed
│       ├── LandingPage.tsx              # Marketing page
│       ├── ClientDashboard.tsx          # Main dashboard
│       ├── ForensicReport.tsx           # Forensic playback
│       └── ...
│
├── test_full_integration.py             # 34-check integration suite
├── test_storage_sdk.py                  # Storage layer tests
├── test_endpoints.py                    # FastAPI endpoint tests
├── test_sdk_timeout.py                  # SDK guard behavioral tests
└── requirements.txt
```

---

## SDK Integration (2 Minutes)

### Step 1 — Get your key
Log in → Dashboard → SDK Management → Generate Key → copy `ash_live_...`

### Step 2 — Install & wrap your LLM

**Python:**
```python
from sdk.agentshield_guard import AgentShieldGuard

guard = AgentShieldGuard(
    api_key="ash_live_YOUR_KEY",
    base_url="https://your-api.ngrok.app",   # or your production URL
    fail_open=True,   # allow traffic if AgentShield is unreachable
)

def handle_user_message(user_input: str) -> str:
    result = guard.verify(user_input, agent_id="my-agent")
    if not result["allowed"]:
        return f"I can't help with that: {result['reason']}"
    return your_llm.generate(user_input)
```

**Node.js:**
```javascript
const axios = require('axios');

async function shieldVerify(userMessage, agentId = 'default') {
  try {
    const { data } = await axios.post(
      'https://your-api.ngrok.app/api/v1/verify',
      { input_text: userMessage, agent_id: agentId },
      { headers: { 'X-API-Key': 'ash_live_YOUR_KEY' }, timeout: 2000 }
    );
    return data;
  } catch (_) {
    return { allowed: true, reason: 'AgentShield unreachable — fail open' };
  }
}
```

### Step 3 — Monitor
Dashboard → SDK Management → Runtime Monitor — see blocked/allowed traffic per agent in real-time.

---

## Production Deployment

```bash
# Backend
APP_ENV=production \
ANTHROPIC_API_KEY=sk-ant-... \
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))") \
DATABASE_URL=postgresql+asyncpg://user:pass@db/agentshield \
REDIS_URL=redis://localhost:6379/0 \
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# Celery worker (optional)
celery -A app.celery_worker worker --loglevel=info

# Frontend
cd frontend && npm run build
# Serve dist/ with nginx or any static host
```

---

## License

MIT — Built for the AI Security Era
Copyright (c) 2026 Yassine

All Rights Reserved.

This repository is publicly available for viewing and evaluation purposes only.

You may NOT:
- Copy this code.
- Modify this code.
- Redistribute this code.
- Use this code in any commercial or non-commercial project.
- Create derivative works.

No rights are granted except the right to view the source code on GitHub.

For licensing or commercial use, contact:
27000467ahmed@gmail.com
