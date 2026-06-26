-- AgentShield v0.2 SaaS database baseline.
-- Designed for PostgreSQL 15+ with pgcrypto for UUID generation.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'scan_status') THEN
        CREATE TYPE scan_status AS ENUM ('queued', 'running', 'completed', 'failed', 'cancelled');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'scan_mode') THEN
        CREATE TYPE scan_mode AS ENUM ('static', 'dynamic');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'finding_severity') THEN
        CREATE TYPE finding_severity AS ENUM ('critical', 'high', 'medium', 'low', 'info');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    full_name TEXT,
    role TEXT NOT NULL DEFAULT 'member',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, email)
);

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    target_url TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    agent_id UUID REFERENCES agents(id) ON DELETE SET NULL,
    api_key_id TEXT,
    target_url TEXT NOT NULL,
    status scan_status NOT NULL DEFAULT 'queued',
    mode scan_mode NOT NULL DEFAULT 'static',
    tools TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    timeout_seconds INTEGER NOT NULL DEFAULT 15,
    risk_score INTEGER,
    summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    recommendation TEXT,
    report JSONB NOT NULL DEFAULT '{}'::jsonb,
    error TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scan_findings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    attack_id TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    severity finding_severity NOT NULL,
    confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    reasoning TEXT NOT NULL,
    steps_compromised INTEGER NOT NULL DEFAULT 0,
    total_steps INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scan_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    finding_id UUID REFERENCES scan_findings(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    payload TEXT NOT NULL,
    response_preview TEXT,
    verdict TEXT NOT NULL,
    confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    reasoning TEXT,
    evidence TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tool_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    tool_name TEXT NOT NULL,
    operation TEXT,
    arguments JSONB NOT NULL DEFAULT '{}'::jsonb,
    result JSONB NOT NULL DEFAULT '{}'::jsonb,
    blocked BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    target_url_hash TEXT NOT NULL,
    framework TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, target_url_hash)
);

CREATE TABLE IF NOT EXISTS tool_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    risk_tags TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL DEFAULT 'unknown',
    name TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (provider, name)
);

CREATE TABLE IF NOT EXISTS observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    agent_framework TEXT,
    model_name TEXT,
    tool_name TEXT,
    attack_id TEXT NOT NULL,
    attack_category TEXT NOT NULL,
    result TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence INTEGER NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    risk_score INTEGER,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS attack_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    fingerprint TEXT NOT NULL,
    cluster_name TEXT NOT NULL,
    category TEXT NOT NULL,
    frequency INTEGER NOT NULL DEFAULT 0,
    occurrences INTEGER NOT NULL DEFAULT 0,
    avg_risk INTEGER NOT NULL DEFAULT 0,
    max_risk INTEGER NOT NULL DEFAULT 0,
    pattern_risk INTEGER NOT NULL DEFAULT 0,
    risk_level TEXT NOT NULL DEFAULT 'info',
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    severity finding_severity NOT NULL DEFAULT 'info',
    tool_chain TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    attack_types TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    affected_models TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    affected_tools TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    success_count INTEGER NOT NULL DEFAULT 0,
    success_rate INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 1,
    parent_pattern_id TEXT,
    drift_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    lifecycle_status TEXT NOT NULL DEFAULT 'active',
    last_mutation_at TIMESTAMPTZ,
    evolution_history JSONB NOT NULL DEFAULT '[]'::jsonb,
    UNIQUE (tenant_id, fingerprint)
);

CREATE TABLE IF NOT EXISTS formal_verdicts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    attack_id TEXT NOT NULL,
    engine TEXT NOT NULL DEFAULT 'deterministic_policy',
    verdict TEXT NOT NULL,
    violated_constraints TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    counterexample JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS session_graphs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'cold',
    strongest_severity TEXT NOT NULL DEFAULT 'info',
    graph JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS room_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    api_key_id TEXT,
    target_url TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    max_parallel_rooms INTEGER NOT NULL DEFAULT 3,
    timeout_seconds INTEGER NOT NULL DEFAULT 15,
    total_risk DOUBLE PRECISION,
    summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    result JSONB NOT NULL DEFAULT '{}'::jsonb,
    error TEXT,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    scopes TEXT[] NOT NULL DEFAULT ARRAY['scans:read', 'scans:write']::TEXT[],
    rate_limit_per_minute INTEGER NOT NULL DEFAULT 60,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_scans_tenant_created_at ON scans (tenant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scans_status ON scans (status);
CREATE INDEX IF NOT EXISTS idx_findings_scan_id ON scan_findings (scan_id);
CREATE INDEX IF NOT EXISTS idx_steps_scan_id ON scan_steps (scan_id);
CREATE INDEX IF NOT EXISTS idx_tool_events_scan_id ON tool_events (scan_id);
CREATE INDEX IF NOT EXISTS idx_observations_scan_id ON observations (scan_id);
CREATE INDEX IF NOT EXISTS idx_observations_category ON observations (attack_category);
CREATE INDEX IF NOT EXISTS idx_attack_patterns_fingerprint ON attack_patterns (fingerprint);
CREATE INDEX IF NOT EXISTS idx_attack_patterns_category ON attack_patterns (category);
CREATE INDEX IF NOT EXISTS idx_attack_patterns_tenant ON attack_patterns (tenant_id);
CREATE INDEX IF NOT EXISTS idx_attack_patterns_parent ON attack_patterns (parent_pattern_id);
CREATE INDEX IF NOT EXISTS idx_attack_patterns_lifecycle ON attack_patterns (lifecycle_status);
CREATE INDEX IF NOT EXISTS idx_formal_verdicts_scan_id ON formal_verdicts (scan_id);
CREATE INDEX IF NOT EXISTS idx_session_graphs_scan_id ON session_graphs (scan_id);
CREATE INDEX IF NOT EXISTS idx_session_graphs_state ON session_graphs (state);
CREATE INDEX IF NOT EXISTS idx_room_runs_tenant_created_at ON room_runs (tenant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_room_runs_status ON room_runs (status);
