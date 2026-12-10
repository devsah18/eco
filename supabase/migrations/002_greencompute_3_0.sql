-- GreenCompute 3.0 — Intelligent Green AI Architecture Schema Migration
-- Preserves all GreenCompute 2.0 tables and adds 3.0 measurement, counterfactual baseline,
-- energy coefficient, carbon snapshot, scheduling recommendation, and sustainability report tables.

-- Update default routing_rules on organizations for 3-tier Gemini architecture
ALTER TABLE public.organizations
    ALTER COLUMN routing_rules SET DEFAULT '{
        "small_threshold": 0.18,
        "complexity_threshold": 0.55,
        "enable_quality_escalation": true,
        "preferred_provider": "gemini",
        "gemini_classifier_model": "gemini-3.5-flash-lite",
        "gemini_small_model": "gemini-3.5-flash-lite",
        "gemini_medium_model": "gemini-4-hydrogen",
        "gemini_large_model": "gemini-4-carbon",
        "baseline_large_model": "gemini-4-carbon",
        "openai_light_model": "gpt-4o-mini",
        "openai_adv_model": "gpt-4o"
    }'::jsonb;

-- 1. Energy Coefficients (reference coefficients for transparent energy accounting)
CREATE TABLE IF NOT EXISTS public.energy_coefficients (
    model_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    tier TEXT NOT NULL CHECK (tier IN ('small', 'medium', 'large')),
    wh_per_1k_input NUMERIC(10,5) NOT NULL,
    wh_per_1k_output NUMERIC(10,5) NOT NULL,
    usd_per_1m_input NUMERIC(10,4) NOT NULL,
    usd_per_1m_output NUMERIC(10,4) NOT NULL,
    hardware_info TEXT NOT NULL,
    uncertainty_pct NUMERIC(5,2) NOT NULL DEFAULT 25.0,
    source_reference TEXT NOT NULL DEFAULT 'Luccioni et al. 2023, IEA 2024, Jegham et al. 2025',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO public.energy_coefficients
    (model_id, provider, tier, wh_per_1k_input, wh_per_1k_output, usd_per_1m_input, usd_per_1m_output, hardware_info, uncertainty_pct)
VALUES
    ('gemini-3.5-flash-lite', 'gemini', 'small', 0.045, 0.135, 0.075, 0.30, 'Google Cloud TPU v5e Lite (PUE 1.10)', 25.0),
    ('gemini-4-hydrogen', 'gemini', 'medium', 0.11, 0.33, 0.15, 0.60, 'Google Cloud TPU v5e / v6e Pod (PUE 1.10)', 25.0),
    ('gemini-4-neon', 'gemini', 'large', 0.55, 1.65, 1.00, 5.00, 'Google Cloud TPU v6e Reasoning Pod (PUE 1.10)', 28.0),
    ('gemini-4-carbon', 'gemini', 'large', 0.82, 2.46, 1.50, 10.00, 'Google Cloud TPU v6e Frontier Pod (PUE 1.10)', 30.0),
    ('gpt-4o-mini', 'openai', 'small', 0.12, 0.36, 0.15, 0.60, 'Cloud GPU Cluster (H100/A100 TensorRT-LLM, PUE 1.15)', 25.0),
    ('gpt-4o', 'openai', 'large', 0.85, 2.55, 2.50, 10.00, 'Cloud Frontier GPU Pod (H100 SXM5, PUE 1.15)', 30.0)
ON CONFLICT (model_id) DO UPDATE SET
    wh_per_1k_input = EXCLUDED.wh_per_1k_input,
    wh_per_1k_output = EXCLUDED.wh_per_1k_output,
    usd_per_1m_input = EXCLUDED.usd_per_1m_input,
    usd_per_1m_output = EXCLUDED.usd_per_1m_output,
    hardware_info = EXCLUDED.hardware_info,
    uncertainty_pct = EXCLUDED.uncertainty_pct,
    updated_at = NOW();

-- 2. AI Request Measurements (separates measured vs estimated vs simulated_demo)
CREATE TABLE IF NOT EXISTS public.ai_request_measurements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    ai_request_id UUID REFERENCES public.ai_requests(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    model_version TEXT,
    tier TEXT NOT NULL CHECK (tier IN ('small', 'medium', 'large', 'lightweight', 'advanced')),
    input_tokens INTEGER NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
    output_tokens INTEGER NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
    request_duration_ms NUMERIC(10,2) NOT NULL DEFAULT 0,
    inference_energy_wh NUMERIC(12,4) NOT NULL DEFAULT 0,
    classifier_energy_wh NUMERIC(12,4) NOT NULL DEFAULT 0,
    escalation_energy_wh NUMERIC(12,4) NOT NULL DEFAULT 0,
    estimated_energy_kwh NUMERIC(14,7) NOT NULL DEFAULT 0,
    measured_energy_kwh NUMERIC(14,7),
    energy_wh NUMERIC(12,4) NOT NULL,
    energy_kwh NUMERIC(14,7) NOT NULL,
    measurement_type TEXT NOT NULL CHECK (measurement_type IN ('measured', 'estimated', 'simulated_demo')),
    methodology TEXT NOT NULL,
    uncertainty_pct NUMERIC(5,2) NOT NULL DEFAULT 25.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ai_req_meas_org_created ON public.ai_request_measurements(organization_id, created_at DESC);

-- 3. Baseline Comparisons (Counterfactual Before vs After Carbon Accounting)
CREATE TABLE IF NOT EXISTS public.baseline_comparisons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    ai_request_id UUID REFERENCES public.ai_requests(id) ON DELETE CASCADE,
    baseline_model_id TEXT NOT NULL,
    routed_model_id TEXT NOT NULL,
    routed_tier TEXT NOT NULL,
    classifier_model TEXT NOT NULL,
    escalated BOOLEAN NOT NULL DEFAULT FALSE,
    region_id TEXT NOT NULL,
    grid_carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    before_energy_wh NUMERIC(12,4) NOT NULL,
    after_energy_wh NUMERIC(12,4) NOT NULL,
    before_co2_kg NUMERIC(14,7) NOT NULL,
    after_co2_kg NUMERIC(14,7) NOT NULL,
    co2_saved_kg NUMERIC(14,7) NOT NULL,
    reduction_pct NUMERIC(6,2) NOT NULL DEFAULT 0,
    before_cost_usd NUMERIC(12,6) NOT NULL DEFAULT 0,
    after_cost_usd NUMERIC(12,6) NOT NULL DEFAULT 0,
    cost_saved_usd NUMERIC(12,6) NOT NULL DEFAULT 0,
    measurement_type TEXT NOT NULL CHECK (measurement_type IN ('measured', 'estimated', 'simulated_demo')),
    methodology TEXT NOT NULL,
    assumptions JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_baseline_cmp_org_created ON public.baseline_comparisons(organization_id, created_at DESC);

-- 4. Carbon Intensity Snapshots
CREATE TABLE IF NOT EXISTS public.carbon_intensity_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    region_id TEXT NOT NULL,
    zone_code TEXT NOT NULL,
    carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    renewable_pct NUMERIC(5,2),
    data_source TEXT NOT NULL,
    data_mode TEXT NOT NULL CHECK (data_mode IN ('live_api', 'simulated_demo')),
    forecast_source TEXT NOT NULL DEFAULT 'simulated_demo',
    freshness_seconds INTEGER NOT NULL DEFAULT 0,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_carbon_snapshots_region_time ON public.carbon_intensity_snapshots(region_id, recorded_at DESC);

-- 5. Scheduling Recommendations (explicitly separate from cloud execution)
CREATE TABLE IF NOT EXISTS public.scheduling_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    scheduled_job_id UUID REFERENCES public.scheduled_jobs(id) ON DELETE SET NULL,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    job_name TEXT NOT NULL,
    workload_type TEXT NOT NULL,
    kwh_demand NUMERIC(12,2) NOT NULL CHECK (kwh_demand > 0),
    preferred_region TEXT NOT NULL,
    recommended_region TEXT NOT NULL,
    scheduled_time TEXT NOT NULL,
    carbon_intensity_gco2_kwh NUMERIC(10,2) NOT NULL,
    baseline_co2_kg NUMERIC(12,3) NOT NULL DEFAULT 0,
    recommended_co2_kg NUMERIC(12,3) NOT NULL DEFAULT 0,
    energy_saved_kwh NUMERIC(12,2) NOT NULL DEFAULT 0,
    co2_saved_kg NUMERIC(12,3) NOT NULL DEFAULT 0,
    reduction_pct NUMERIC(5,2) NOT NULL DEFAULT 0,
    data_residency TEXT NOT NULL DEFAULT 'any',
    max_latency_ms INTEGER NOT NULL DEFAULT 100,
    max_delay_hours INTEGER NOT NULL DEFAULT 12,
    allow_region_shift BOOLEAN NOT NULL DEFAULT TRUE,
    priority TEXT NOT NULL DEFAULT 'carbon',
    execution_mode TEXT NOT NULL DEFAULT 'recommendation_only',
    cloud_executed BOOLEAN NOT NULL DEFAULT FALSE,
    data_source TEXT NOT NULL,
    data_mode TEXT NOT NULL CHECK (data_mode IN ('live_api', 'simulated_demo')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_sched_recs_org_created ON public.scheduling_recommendations(organization_id, created_at DESC);

-- 6. Sustainability Reports
CREATE TABLE IF NOT EXISTS public.sustainability_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    report_name TEXT NOT NULL,
    date_range_preset TEXT NOT NULL DEFAULT '30d',
    start_date TIMESTAMPTZ,
    end_date TIMESTAMPTZ,
    summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    export_format TEXT NOT NULL DEFAULT 'json' CHECK (export_format IN ('json', 'csv')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_reports_org_created ON public.sustainability_reports(organization_id, created_at DESC);

-- ==========================================
-- ROW LEVEL SECURITY (RLS) FOR NEW TABLES
-- ==========================================

ALTER TABLE public.energy_coefficients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_request_measurements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.baseline_comparisons ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.carbon_intensity_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scheduling_recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sustainability_reports ENABLE ROW LEVEL SECURITY;

CREATE POLICY "energy_coefficients_public_read" ON public.energy_coefficients
    FOR SELECT USING (TRUE);

CREATE POLICY "carbon_snapshots_public_read" ON public.carbon_intensity_snapshots
    FOR SELECT USING (TRUE);

CREATE POLICY "ai_req_meas_org_isolation" ON public.ai_request_measurements
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "baseline_cmp_org_isolation" ON public.baseline_comparisons
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "sched_recs_org_isolation" ON public.scheduling_recommendations
    FOR ALL USING (public.is_org_member(organization_id));

CREATE POLICY "reports_org_isolation" ON public.sustainability_reports
    FOR ALL USING (public.is_org_member(organization_id));
