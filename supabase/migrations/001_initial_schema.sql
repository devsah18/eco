95-- GreenCompute 2.0 — Initial Multi-Tenant SaaS Schema & RLS Policies
-- Run this migration in Supabase SQL Editor or via Supabase CLI (`supabase db push`).

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. profiles (mirrors auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    avatar_url TEXT,
    default_organization_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. organizations
CREATE TABLE IF NOT EXISTS public.organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL CHECK (char_length(name) >= 2),
    slug TEXT UNIQUE NOT NULL,
    routing_rules JSONB NOT NULL DEFAULT '{
        "complexity_threshold": 0.45,
        "enable_quality_escalation": true,
        "preferred_provider": "auto",
        "openai_light_model": "gpt-4o-mini",
        "openai_adv_model": "gpt-4o",
        "gemini_light_model": "gemini-2.5-flash",
        "gemini_adv_model": "gemini-2.5-pro"
    }'::jsonb,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.profiles
    ADD CONSTRAINT fk_profiles_default_org
    FOREIGN KEY (default_organization_id) REFERENCES public.organizations(id) ON DELETE SET NULL;

-- 3. organization_members
CREATE TABLE IF NOT EXISTS public.organization_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
    invited_email TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (organization_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_org_members_org ON public.organization_members(organization_id);
CREATE INDEX IF NOT EXISTS idx_org_members_user ON public.organization_members(user_id);

-- 4. projects
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    environment TEXT NOT NULL DEFAULT 'production' CHECK (environment IN ('development', 'staging', 'production')),
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_projects_org ON public.projects(organization_id);

-- 5. ai_requests
CREATE TABLE IF NOT EXISTS public.ai_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    prompt_preview TEXT NOT NULL,
    complexity_score NUMERIC(4,2) NOT NULL CHECK (complexity_score >= 0 AND complexity_score <= 1),
    selected_tier TEXT NOT NULL CHECK (selected_tier IN ('small', 'medium', 'large', 'lightweight', 'advanced')),
    escalated BOOLEAN NOT NULL DEFAULT FALSE,
    escalation_reason TEXT,
    fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
    explanation JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ai_requests_org_created ON public.ai_requests(organization_id, created_at DESC);

-- 6. model_usage
CREATE TABLE IF NOT EXISTS public.model_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ai_request_id UUID NOT NULL REFERENCES public.ai_requests(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    model_version TEXT,
    input_tokens INTEGER NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
    output_tokens INTEGER NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
    latency_ms NUMERIC(10,2) NOT NULL DEFAULT 0,
    estimated_cost_usd NUMERIC(12,6) NOT NULL DEFAULT 0,
    cost_saved_usd NUMERIC(12,6) NOT NULL DEFAULT 0,
    is_live_api BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_model_usage_org_created ON public.model_usage(organization_id, created_at DESC);

-- 7. energy_measurements
CREATE TABLE IF NOT EXISTS public.energy_measurements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    ai_request_id UUID REFERENCES public.ai_requests(id) ON DELETE SET NULL,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    hardware_info TEXT,
    region_id TEXT NOT NULL,
    grid_carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    energy_wh NUMERIC(12,4) NOT NULL,
    energy_kwh NUMERIC(14,7) NOT NULL,
    baseline_energy_wh NUMERIC(12,4) NOT NULL,
    energy_saved_wh NUMERIC(12,4) NOT NULL,
    co2_kg NUMERIC(14,7) NOT NULL,
    co2_saved_kg NUMERIC(14,7) NOT NULL,
    measurement_type TEXT NOT NULL CHECK (measurement_type IN ('measured', 'estimated', 'simulated_demo')),
    methodology TEXT NOT NULL,
    uncertainty_pct NUMERIC(5,2) NOT NULL DEFAULT 25.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_energy_org_created ON public.energy_measurements(organization_id, created_at DESC);

-- 8. carbon_intensity_records
CREATE TABLE IF NOT EXISTS public.carbon_intensity_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    region_id TEXT NOT NULL,
    zone_code TEXT NOT NULL,
    carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    renewable_pct NUMERIC(5,2),
    data_source TEXT NOT NULL,
    data_mode TEXT NOT NULL CHECK (data_mode IN ('live_api', 'simulated_demo')),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_carbon_region_time ON public.carbon_intensity_records(region_id, recorded_at DESC);

-- 9. scheduled_jobs
CREATE TABLE IF NOT EXISTS public.scheduled_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    project_id UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    job_name TEXT NOT NULL,
    workload_type TEXT NOT NULL,
    kwh_demand NUMERIC(12,2) NOT NULL CHECK (kwh_demand > 0),
    preferred_region TEXT NOT NULL,
    recommended_region TEXT NOT NULL,
    scheduled_time TEXT NOT NULL,
    carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    energy_saved_kwh NUMERIC(12,2) NOT NULL DEFAULT 0,
    co2_saved_kg NUMERIC(12,3) NOT NULL DEFAULT 0,
    reduction_pct NUMERIC(5,2) NOT NULL DEFAULT 0,
    data_residency TEXT NOT NULL DEFAULT 'any',
    max_latency_ms INTEGER NOT NULL DEFAULT 100,
    priority TEXT NOT NULL DEFAULT 'carbon',
    execution_mode TEXT NOT NULL DEFAULT 'recommendation_only',
    status TEXT NOT NULL DEFAULT 'Recommended',
    data_source TEXT NOT NULL,
    data_mode TEXT NOT NULL CHECK (data_mode IN ('live_api', 'simulated_demo')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_scheduled_jobs_org_created ON public.scheduled_jobs(organization_id, created_at DESC);

-- 10. activity_logs
CREATE TABLE IF NOT EXISTS public.activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES public.organizations(id) ON DELETE CASCADE,
    actor_user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_activity_logs_org_created ON public.activity_logs(organization_id, created_at DESC);

-- 11. subscriptions
CREATE TABLE IF NOT EXISTS public.subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID UNIQUE NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    plan_tier TEXT NOT NULL DEFAULT 'starter' CHECK (plan_tier IN ('starter', 'pro', 'enterprise')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'trialing', 'past_due', 'canceled')),
    monthly_prompt_quota INTEGER NOT NULL DEFAULT 50000,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ==========================================
-- ROW LEVEL SECURITY (RLS) HELPER & POLICIES
-- ==========================================

CREATE OR REPLACE FUNCTION public.is_org_member(org_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.organization_members m
    WHERE m.organization_id = org_id
      AND m.user_id = auth.uid()
  );
$$;

CREATE OR REPLACE FUNCTION public.has_org_role(org_id UUID, allowed_roles TEXT[])
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.organization_members m
    WHERE m.organization_id = org_id
      AND m.user_id = auth.uid()
      AND m.role = ANY(allowed_roles)
  );
$$;

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organization_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_usage ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.energy_measurements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.carbon_intensity_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheduled_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activity_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subscriptions ENABLE ROW LEVEL SECURITY;

-- Profiles: users can read/update only their own profile
CREATE POLICY "profiles_select_own" ON public.profiles
    FOR SELECT USING (id = auth.uid());
CREATE POLICY "profiles_update_own" ON public.profiles
    FOR UPDATE USING (id = auth.uid());

-- Organizations: visible only to members; admins/owners can update
CREATE POLICY "orgs_select_member" ON public.organizations
    FOR SELECT USING (public.is_org_member(id));
CREATE POLICY "orgs_update_admin" ON public.organizations
    FOR UPDATE USING (public.has_org_role(id, ARRAY['owner', 'admin']));

-- Organization Members: visible to members; manageable by owner/admin
CREATE POLICY "org_members_select" ON public.organization_members
    FOR SELECT USING (public.is_org_member(organization_id));
CREATE POLICY "org_members_manage" ON public.organization_members
    FOR ALL USING (public.has_org_role(organization_id, ARRAY['owner', 'admin']));

-- Tenant-scoped tables
CREATE POLICY "projects_org_isolation" ON public.projects
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "ai_requests_org_isolation" ON public.ai_requests
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "model_usage_org_isolation" ON public.model_usage
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "energy_measurements_org_isolation" ON public.energy_measurements
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "scheduled_jobs_org_isolation" ON public.scheduled_jobs
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "activity_logs_org_isolation" ON public.activity_logs
    FOR SELECT USING (public.is_org_member(organization_id));

CREATE POLICY "subscriptions_org_isolation" ON public.subscriptions
    FOR SELECT USING (public.is_org_member(organization_id));

-- Carbon intensity records are public grid reference data
CREATE POLICY "carbon_records_public_read" ON public.carbon_intensity_records
    FOR SELECT USING (TRUE);
