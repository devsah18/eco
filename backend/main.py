import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai_providers import execute_routed_prompt
from baseline_engine import build_counterfactual_comparison
from carbon_data import get_regions_with_forecast, recommend_optimal_route
from config import settings
from energy_meter import energy_meter
from routing import DEFAULT_ROUTING_RULES, classify_prompt_smart
from security import check_role_permission, enforce_rate_limit, get_current_user
from storage import DEFAULT_ORG_ID, repo

app = FastAPI(
    title=settings.APP_NAME,
    description="Production-Ready Sustainable AI Routing & Carbon-Aware Compute SaaS API",
    version=settings.APP_VERSION,
    dependencies=[Depends(enforce_rate_limit)],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Organization-Id"],
)


# --- Request Schemas ---

class CreateOrgRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)


class RoutingRulesUpdate(BaseModel):
    small_threshold: float = Field(default=0.18, ge=0.05, le=0.6)
    complexity_threshold: float = Field(default=0.55, ge=0.25, le=0.95)
    enable_quality_escalation: bool = Field(default=True)
    preferred_provider: str = Field(default="gemini", pattern="^(auto|openai|gemini)$")
    gemini_classifier_model: str = Field(default=settings.GEMINI_CLASSIFIER_MODEL, min_length=2, max_length=64)
    gemini_small_model: str = Field(default=settings.GEMINI_SMALL_MODEL, min_length=2, max_length=64)
    gemini_medium_model: str = Field(default=settings.GEMINI_MEDIUM_MODEL, min_length=2, max_length=64)
    gemini_large_model: str = Field(default=settings.GEMINI_LARGE_MODEL, min_length=2, max_length=64)
    baseline_large_model: str = Field(default=settings.BASELINE_LARGE_MODEL, min_length=2, max_length=64)
    openai_light_model: str = Field(default=settings.OPENAI_LIGHT_MODEL, min_length=2, max_length=64)
    openai_adv_model: str = Field(default=settings.OPENAI_ADV_MODEL, min_length=2, max_length=64)


class InviteMemberRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=120)
    role: str = Field(default="member", pattern="^(owner|admin|member|viewer)$")


class UpdateRoleRequest(BaseModel):
    role: str = Field(..., pattern="^(owner|admin|member|viewer)$")


class EcoPromptRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=8000)
    region_id: str = Field(default="us-east-1", max_length=32)


class GreenRoutePreviewRequest(BaseModel):
    kwh_demand: float = Field(default=120.0, ge=1.0, le=50000.0)
    max_delay_hours: int = Field(default=12, ge=0, le=23)
    allow_region_shift: bool = Field(default=True)
    preferred_region: str = Field(default="us-east-1", max_length=32)
    max_latency_ms: int = Field(default=100, ge=10, le=1000)
    data_residency: str = Field(default="any", pattern="^(any|EU|US|CA|APAC)$")
    priority: str = Field(default="carbon", pattern="^(carbon|balanced|cost|urgent)$")


class GreenRouteScheduleRequest(GreenRoutePreviewRequest):
    job_name: str = Field(..., min_length=2, max_length=120)
    workload_type: str = Field(default="Model Training", max_length=64)


# --- Helpers ---

async def resolve_org_context(
    user: Dict[str, Any],
    x_organization_id: Optional[str],
    minimum_role: str = "viewer",
) -> str:
    orgs = await repo.list_user_organizations(user)
    if not orgs:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No organization workspace found. Please create an organization first.",
        )

    target_org_id = x_organization_id or orgs[0]["id"]
    role = await repo.get_user_org_role(user, target_org_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you are not a member of this organization.",
        )
    check_role_permission(role, minimum_role)
    return target_org_id


# --- Health & Configuration Status ---

@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "supabase_configured": settings.supabase_configured,
        "ai_providers": settings.ai_providers_configured,
        "carbon_providers": settings.carbon_providers_configured,
    }


# --- Auth & Workspace Management ---

@app.get("/api/auth/me")
async def get_me(user: Dict[str, Any] = Depends(get_current_user)):
    orgs = await repo.list_user_organizations(user)
    return {
        "user": user,
        "organizations": orgs,
        "supabase_configured": settings.supabase_configured,
    }


@app.post("/api/organizations")
async def create_org(req: CreateOrgRequest, user: Dict[str, Any] = Depends(get_current_user)):
    org = await repo.create_organization(user, req.name.strip())
    return {"organization": org}


@app.get("/api/organizations/{org_id}/settings")
async def get_org_settings(org_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "viewer")
    org = await repo.get_organization(org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    return {
        "organization": org,
        "routing_rules": org.get("routing_rules") or DEFAULT_ROUTING_RULES,
        "ai_providers": settings.ai_providers_configured,
        "carbon_providers": settings.carbon_providers_configured,
    }


@app.put("/api/organizations/{org_id}/routing-rules")
async def update_org_routing_rules(
    org_id: str,
    req: RoutingRulesUpdate,
    user: Dict[str, Any] = Depends(get_current_user),
):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "admin")
    updated = await repo.update_routing_rules(org_id, user, req.model_dump())
    return {"routing_rules": updated}


@app.get("/api/organizations/{org_id}/members")
async def list_org_members(org_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "viewer")
    members = await repo.list_members(org_id)
    return {"members": members}


@app.post("/api/organizations/{org_id}/members")
async def invite_org_member(
    org_id: str,
    req: InviteMemberRequest,
    user: Dict[str, Any] = Depends(get_current_user),
):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "admin")
    try:
        member = await repo.invite_member(org_id, user, req.email.strip(), req.role)
        return {"member": member}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/api/organizations/{org_id}/members/{member_id}")
async def update_org_member_role(
    org_id: str,
    member_id: str,
    req: UpdateRoleRequest,
    user: Dict[str, Any] = Depends(get_current_user),
):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "admin")
    try:
        member = await repo.update_member_role(org_id, user, member_id, req.role)
        return {"member": member}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.delete("/api/organizations/{org_id}/members/{member_id}")
async def remove_org_member(
    org_id: str,
    member_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
):
    role = await repo.get_user_org_role(user, org_id)
    check_role_permission(role, "admin")
    await repo.remove_member(org_id, user, member_id)
    return {"status": "removed"}


# --- Phase 1 & 3: EcoPrompt Smart AI Routing + Defensible Energy Measurement ---

@app.post("/api/ecoprompt")
async def run_ecoprompt(
    req: EcoPromptRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    x_organization_id: Optional[str] = Header(default=None),
):
    org_id = await resolve_org_context(user, x_organization_id, minimum_role="member")
    org = await repo.get_organization(org_id)
    rules = (org or {}).get("routing_rules") or DEFAULT_ROUTING_RULES

    routing_analysis = await classify_prompt_smart(req.prompt, rules)
    exec_result = await execute_routed_prompt(
        prompt=req.prompt,
        tier=routing_analysis["tier"],
        rules=rules,
    )

    regions = await get_regions_with_forecast()
    region_obj = next((r for r in regions if r["id"] == req.region_id), regions[4])
    grid_intensity = float(region_obj["carbon_intensity"])
    baseline_model_id = rules.get("baseline_large_model") or rules.get("gemini_large_model") or settings.BASELINE_LARGE_MODEL

    energy_rec = energy_meter.measure_with_codecarbon_if_available(
        provider=exec_result["provider"],
        model_id=exec_result["model_id"],
        tier=exec_result["final_tier"],
        input_tokens=exec_result["input_tokens"],
        output_tokens=exec_result["output_tokens"],
        request_duration_ms=exec_result["total_latency_ms"],
        region_id=region_obj["id"],
        grid_carbon_intensity=grid_intensity,
        is_live_api=exec_result["is_live_api"],
        classifier_telemetry=routing_analysis.get("classifier_telemetry"),
        escalation_overhead=exec_result.get("escalation_overhead"),
        baseline_model_id=baseline_model_id,
    )

    counterfactual = build_counterfactual_comparison(
        energy_rec=energy_rec,
        baseline_model_id=baseline_model_id,
        routed_tier=exec_result["final_tier"],
        escalated=exec_result["escalated"],
        classifier_model=(routing_analysis.get("classifier_telemetry") or {}).get("model_id", "deterministic_analyzer"),
    )

    record_id = f"req-{uuid.uuid4().hex[:8]}"
    persisted = {
        "id": record_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt_preview": req.prompt[:200],
        "tier": exec_result["final_tier"],
        "complexity_score": routing_analysis["complexity_score"],
        "explanation": routing_analysis["explanation"],
        "escalated": exec_result["escalated"],
        "escalation_reason": exec_result["escalation_reason"],
        "fallback_used": exec_result["fallback_used"],
        "is_live_api": exec_result["is_live_api"],
        "response_mode": exec_result["response_mode"],
        "latency_ms": exec_result["total_latency_ms"],
        "baseline_model_id": baseline_model_id,
        "baseline_comparison": counterfactual,
        **energy_rec.to_dict(),
    }
    await repo.record_ai_execution(org_id, user, persisted)

    return {
        "id": record_id,
        "routing": routing_analysis,
        "execution": {
            "provider": energy_rec.provider,
            "model_id": exec_result["model_id"],
            "model_version": energy_rec.model_version,
            "tier": exec_result["final_tier"],
            "is_live_api": exec_result["is_live_api"],
            "response_mode": exec_result["response_mode"],
            "escalated": exec_result["escalated"],
            "escalation_reason": exec_result["escalation_reason"],
            "fallback_used": exec_result["fallback_used"],
            "provider_errors": exec_result.get("provider_errors", []),
            "attempts": exec_result.get("attempts", []),
            "latency_ms": exec_result["total_latency_ms"],
            "input_tokens": exec_result["input_tokens"],
            "output_tokens": exec_result["output_tokens"],
            "total_input_tokens": exec_result.get("total_input_tokens", exec_result["input_tokens"]),
            "total_output_tokens": exec_result.get("total_output_tokens", exec_result["output_tokens"]),
        },
        "energy": energy_rec.to_dict(),
        "counterfactual": counterfactual,
        "answer": exec_result["answer"],
    }


# --- Phase 2: GreenRoute Live Carbon-Aware Scheduling ---

@app.get("/api/greenroute/regions")
async def list_regions():
    regions = await get_regions_with_forecast()
    return {"regions": regions, "carbon_providers": settings.carbon_providers_configured}


@app.post("/api/greenroute/preview")
async def preview_greenroute(req: GreenRoutePreviewRequest):
    try:
        return await recommend_optimal_route(
            kwh_demand=req.kwh_demand,
            max_delay_hours=req.max_delay_hours,
            allow_region_shift=req.allow_region_shift,
            preferred_region=req.preferred_region,
            max_latency_ms=req.max_latency_ms,
            data_residency=req.data_residency,
            priority=req.priority,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/greenroute/schedule")
async def schedule_greenroute(
    req: GreenRouteScheduleRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    x_organization_id: Optional[str] = Header(default=None),
):
    org_id = await resolve_org_context(user, x_organization_id, minimum_role="member")
    try:
        rec = await recommend_optimal_route(
            kwh_demand=req.kwh_demand,
            max_delay_hours=req.max_delay_hours,
            allow_region_shift=req.allow_region_shift,
            preferred_region=req.preferred_region,
            max_latency_ms=req.max_latency_ms,
            data_residency=req.data_residency,
            priority=req.priority,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    opt = rec["optimal"]
    base = rec["baseline"]
    job_record = {
        "id": f"job-{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "job_name": req.job_name,
        "workload_type": req.workload_type,
        "kwh_demand": req.kwh_demand,
        "preferred_region": req.preferred_region,
        "recommended_region": opt["region_id"],
        "region_name": opt["region_name"],
        "scheduled_time": opt["scheduled_time"],
        "carbon_intensity": opt["carbon_intensity"],
        "baseline_co2_kg": base["co2_kg"],
        "recommended_co2_kg": opt["co2_kg"],
        "energy_saved_kwh": rec["energy_saved_kwh"],
        "co2_saved_kg": rec["co2_saved_kg"],
        "reduction_pct": rec["reduction_pct"],
        "data_residency": req.data_residency,
        "max_latency_ms": req.max_latency_ms,
        "max_delay_hours": req.max_delay_hours,
        "allow_region_shift": req.allow_region_shift,
        "priority": req.priority,
        "execution_mode": rec["execution_mode"],
        "cloud_executed": False,
        "status": "Recommended",
        "data_source": opt["data_source"],
        "data_mode": opt["data_mode"],
    }
    await repo.record_scheduled_job(org_id, user, job_record)
    return {"job": job_record, "recommendation": rec}


# --- Organization-Isolated Analytics Dashboard & Sustainability Reports ---

@app.get("/api/dashboard")
async def get_dashboard(
    range_preset: str = Query(default="30d", pattern="^(today|7d|30d|custom|all)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
    x_organization_id: Optional[str] = Header(default=None),
):
    org_id = await resolve_org_context(user, x_organization_id, minimum_role="viewer")
    return await repo.get_org_dashboard(org_id, range_preset=range_preset, start_date=start_date, end_date=end_date)


class ExportReportRequest(BaseModel):
    report_name: str = Field(default="GreenCompute Sustainability Report", min_length=2, max_length=120)
    range_preset: str = Field(default="30d", pattern="^(today|7d|30d|custom|all)$")
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    export_format: str = Field(default="json", pattern="^(json|csv)$")


@app.post("/api/dashboard/export")
async def export_sustainability_report(
    req: ExportReportRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    x_organization_id: Optional[str] = Header(default=None),
):
    org_id = await resolve_org_context(user, x_organization_id, minimum_role="viewer")
    dash = await repo.get_org_dashboard(
        org_id,
        range_preset=req.range_preset,
        start_date=req.start_date,
        end_date=req.end_date,
    )
    summary = {
        "kpis": dash["kpis"],
        "before_vs_after": dash["before_vs_after"],
        "measurement_breakdown": dash["measurement_breakdown"],
        "model_split": dash["model_split"],
        "region_breakdown": dash["region_breakdown"],
    }
    saved = await repo.save_sustainability_report(
        org_id,
        user,
        {
            "report_name": req.report_name,
            "date_range_preset": req.range_preset,
            "start_date": req.start_date,
            "end_date": req.end_date,
            "summary": summary,
            "export_format": req.export_format,
        },
    )
    return {"report": saved, "dashboard": dash}
