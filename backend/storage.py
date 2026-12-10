import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from routing import DEFAULT_ROUTING_RULES
from supabase_client import supabase_db

DATA_FILE = Path(__file__).parent / "greencompute_state_v3.json"

DEFAULT_ORG_ID = "00000000-0000-0000-0000-000000000001"
DEFAULT_USER_ID = "demo-owner-1"

DEFAULT_LOCAL_STATE: Dict[str, Any] = {
    "organizations": [
        {
            "id": DEFAULT_ORG_ID,
            "name": "GreenCompute Demo Corp",
            "slug": "greencompute-demo-corp",
            "routing_rules": DEFAULT_ROUTING_RULES,
            "plan_tier": "pro",
            "created_at": "2026-12-01T00:00:00Z",
        }
    ],
    "members": [
        {
            "id": "mem-1",
            "organization_id": DEFAULT_ORG_ID,
            "user_id": DEFAULT_USER_ID,
            "email": "founder@greencompute.dev",
            "full_name": "Alex Rivera (Local Demo)",
            "role": "owner",
            "created_at": "2026-12-01T00:00:00Z",
        },
        {
            "id": "mem-2",
            "organization_id": DEFAULT_ORG_ID,
            "user_id": "demo-admin-2",
            "email": "infra@greencompute.dev",
            "full_name": "Priya Nair",
            "role": "admin",
            "created_at": "2026-12-02T00:00:00Z",
        },
    ],
    "ai_requests": [
        {
            "id": "req-seed-1",
            "organization_id": DEFAULT_ORG_ID,
            "user_id": DEFAULT_USER_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_preview": "What is Artificial Intelligence? Explain its main types briefly.",
            "tier": "small",
            "provider": "gemini (simulated_demo)",
            "model_id": "gemini-3.5-flash-lite",
            "baseline_model_id": "gemini-4-carbon",
            "complexity_score": 0.14,
            "input_tokens": 14,
            "output_tokens": 85,
            "latency_ms": 38.0,
            "inference_energy_wh": 0.0121,
            "classifier_energy_wh": 0.0,
            "escalation_energy_wh": 0.0,
            "energy_wh": 0.0121,
            "energy_kwh": 0.0000121,
            "baseline_energy_wh": 0.2206,
            "energy_saved_wh": 0.2085,
            "region_id": "us-east-1",
            "grid_carbon_intensity_gco2_kwh": 365.0,
            "co2_kg": 0.0000044,
            "baseline_co2_kg": 0.0000805,
            "co2_saved_kg": 0.0000761,
            "estimated_cost_usd": 0.000027,
            "baseline_cost_usd": 0.000871,
            "cost_saved_usd": 0.000844,
            "measurement_type": "simulated_demo",
            "methodology": "Token-weighted inference model (simulated demo counts).",
            "uncertainty_pct": 25.0,
            "escalated": False,
        }
    ],
    "baseline_comparisons": [],
    "scheduled_jobs": [
        {
            "id": "job-seed-1",
            "organization_id": DEFAULT_ORG_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "job_name": "Nightly Embedding Refresh",
            "workload_type": "Vector Embeddings",
            "kwh_demand": 140.0,
            "preferred_region": "us-east-1",
            "recommended_region": "eu-north-1",
            "region_name": "Stockholm, Sweden",
            "scheduled_time": "03:00 UTC",
            "carbon_intensity": 24,
            "energy_saved_kwh": 16.8,
            "co2_saved_kg": 59.58,
            "reduction_pct": 94.0,
            "data_residency": "any",
            "max_latency_ms": 100,
            "priority": "carbon",
            "execution_mode": "recommendation_only",
            "cloud_executed": False,
            "status": "Recommended",
            "data_source": "Simulated Demo Baseline (No live carbon API key)",
            "data_mode": "simulated_demo",
        }
    ],
    "sustainability_reports": [],
    "activity_logs": [
        {
            "id": "act-seed-1",
            "organization_id": DEFAULT_ORG_ID,
            "actor_email": "founder@greencompute.dev",
            "action": "workspace.initialized",
            "resource_type": "organization",
            "resource_id": DEFAULT_ORG_ID,
            "created_at": "2026-12-09T09:00:00Z",
        }
    ],
}


def _load_local() -> Dict[str, Any]:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    _save_local(DEFAULT_LOCAL_STATE)
    return json.loads(json.dumps(DEFAULT_LOCAL_STATE))


def _save_local(state: Dict[str, Any]) -> None:
    DATA_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base}-{uuid.uuid4().hex[:5]}"


class TenantRepository:
    async def ensure_profile(self, user: Dict[str, Any]) -> None:
        if not supabase_db.enabled:
            return
        await supabase_db.upsert(
            "profiles",
            {
                "id": user["id"],
                "email": user["email"],
                "full_name": user.get("full_name") or user["email"].split("@")[0],
            },
        )

    async def list_user_organizations(self, user: Dict[str, Any]) -> List[Dict[str, Any]]:
        if supabase_db.enabled:
            await self.ensure_profile(user)
            memberships = await supabase_db.select(
                "organization_members",
                {"user_id": f"eq.{user['id']}", "select": "role,organization_id,organizations(*)"},
            )
            orgs = []
            for m in memberships:
                org = m.get("organizations")
                if org:
                    orgs.append({**org, "role": m["role"]})
            return orgs

        state = _load_local()
        user_memberships = {
            m["organization_id"]: m["role"]
            for m in state["members"]
            if m["user_id"] == user["id"] or m["email"] == user["email"]
        }
        return [
            {**org, "role": user_memberships[org["id"]]}
            for org in state["organizations"]
            if org["id"] in user_memberships
        ]

    async def get_user_org_role(self, user: Dict[str, Any], org_id: str) -> Optional[str]:
        if supabase_db.enabled:
            rows = await supabase_db.select(
                "organization_members",
                {"organization_id": f"eq.{org_id}", "user_id": f"eq.{user['id']}", "select": "role"},
            )
            return rows[0]["role"] if rows else None

        state = _load_local()
        for m in state["members"]:
            if m["organization_id"] == org_id and (m["user_id"] == user["id"] or m["email"] == user["email"]):
                return m["role"]
        return None

    async def create_organization(self, user: Dict[str, Any], name: str) -> Dict[str, Any]:
        if supabase_db.enabled:
            await self.ensure_profile(user)
            org = await supabase_db.insert(
                "organizations",
                {"name": name, "slug": _slugify(name), "created_by": user["id"]},
            )
            await supabase_db.insert(
                "organization_members",
                {"organization_id": org["id"], "user_id": user["id"], "role": "owner"},
            )
            await supabase_db.insert(
                "subscriptions",
                {"organization_id": org["id"], "plan_tier": "starter", "status": "active"},
            )
            await self.log_activity(org["id"], user, "organization.created", "organization", org["id"])
            return {**org, "role": "owner"}

        state = _load_local()
        org_id = str(uuid.uuid4())
        org = {
            "id": org_id,
            "name": name,
            "slug": _slugify(name),
            "routing_rules": dict(DEFAULT_ROUTING_RULES),
            "plan_tier": "starter",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        state["organizations"].append(org)
        state["members"].append({
            "id": f"mem-{uuid.uuid4().hex[:8]}",
            "organization_id": org_id,
            "user_id": user["id"],
            "email": user["email"],
            "full_name": user.get("full_name", ""),
            "role": "owner",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        _save_local(state)
        await self.log_activity(org_id, user, "organization.created", "organization", org_id)
        return {**org, "role": "owner"}

    async def get_organization(self, org_id: str) -> Optional[Dict[str, Any]]:
        if supabase_db.enabled:
            rows = await supabase_db.select("organizations", {"id": f"eq.{org_id}"})
            return rows[0] if rows else None

        state = _load_local()
        return next((o for o in state["organizations"] if o["id"] == org_id), None)

    async def update_routing_rules(self, org_id: str, user: Dict[str, Any], rules: Dict[str, Any]) -> Dict[str, Any]:
        merged = {**DEFAULT_ROUTING_RULES, **rules}
        if supabase_db.enabled:
            rows = await supabase_db.update(
                "organizations",
                {"id": f"eq.{org_id}"},
                {"routing_rules": merged, "updated_at": datetime.now(timezone.utc).isoformat()},
            )
            await self.log_activity(org_id, user, "routing_rules.updated", "organization", org_id)
            return rows[0]["routing_rules"] if rows else merged

        state = _load_local()
        for o in state["organizations"]:
            if o["id"] == org_id:
                o["routing_rules"] = merged
        _save_local(state)
        await self.log_activity(org_id, user, "routing_rules.updated", "organization", org_id)
        return merged

    async def list_members(self, org_id: str) -> List[Dict[str, Any]]:
        if supabase_db.enabled:
            rows = await supabase_db.select(
                "organization_members",
                {"organization_id": f"eq.{org_id}", "select": "id,user_id,role,invited_email,created_at,profiles(email,full_name)"},
            )
            return [
                {
                    "id": r["id"],
                    "organization_id": org_id,
                    "user_id": r["user_id"],
                    "role": r["role"],
                    "email": (r.get("profiles") or {}).get("email") or r.get("invited_email") or "",
                    "full_name": (r.get("profiles") or {}).get("full_name") or "",
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

        state = _load_local()
        return [m for m in state["members"] if m["organization_id"] == org_id]

    async def invite_member(self, org_id: str, actor: Dict[str, Any], email: str, role: str) -> Dict[str, Any]:
        if supabase_db.enabled:
            profiles = await supabase_db.select("profiles", {"email": f"eq.{email}"})
            if not profiles:
                raise ValueError("User must register an account first before being added to an organization.")
            target = profiles[0]
            row = await supabase_db.upsert(
                "organization_members",
                {
                    "organization_id": org_id,
                    "user_id": target["id"],
                    "role": role,
                    "invited_email": email,
                },
            )
            await self.log_activity(org_id, actor, "member.invited", "organization_member", email)
            return {**row, "email": email, "full_name": target.get("full_name", "")}

        state = _load_local()
        existing = next(
            (m for m in state["members"] if m["organization_id"] == org_id and m["email"].lower() == email.lower()),
            None,
        )
        if existing:
            existing["role"] = role
            _save_local(state)
            await self.log_activity(org_id, actor, "member.role_updated", "organization_member", email)
            return existing

        member = {
            "id": f"mem-{uuid.uuid4().hex[:8]}",
            "organization_id": org_id,
            "user_id": f"user-{uuid.uuid4().hex[:8]}",
            "email": email,
            "full_name": email.split("@")[0],
            "role": role,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        state["members"].append(member)
        _save_local(state)
        await self.log_activity(org_id, actor, "member.invited", "organization_member", email)
        return member

    async def update_member_role(self, org_id: str, actor: Dict[str, Any], member_id: str, role: str) -> Dict[str, Any]:
        if supabase_db.enabled:
            rows = await supabase_db.update(
                "organization_members",
                {"id": f"eq.{member_id}", "organization_id": f"eq.{org_id}"},
                {"role": role},
            )
            if not rows:
                raise ValueError("Member not found in organization.")
            await self.log_activity(org_id, actor, "member.role_updated", "organization_member", member_id)
            return rows[0]

        state = _load_local()
        for m in state["members"]:
            if m["id"] == member_id and m["organization_id"] == org_id:
                m["role"] = role
                _save_local(state)
                await self.log_activity(org_id, actor, "member.role_updated", "organization_member", member_id)
                return m
        raise ValueError("Member not found in organization.")

    async def remove_member(self, org_id: str, actor: Dict[str, Any], member_id: str) -> None:
        if supabase_db.enabled:
            await supabase_db.delete(
                "organization_members",
                {"id": f"eq.{member_id}", "organization_id": f"eq.{org_id}"},
            )
            await self.log_activity(org_id, actor, "member.removed", "organization_member", member_id)
            return

        state = _load_local()
        state["members"] = [
            m for m in state["members"] if not (m["id"] == member_id and m["organization_id"] == org_id)
        ]
        _save_local(state)
        await self.log_activity(org_id, actor, "member.removed", "organization_member", member_id)

    async def record_ai_execution(self, org_id: str, user: Dict[str, Any], record: Dict[str, Any]) -> None:
        if supabase_db.enabled:
            ai_req = await supabase_db.insert(
                "ai_requests",
                {
                    "organization_id": org_id,
                    "user_id": user["id"],
                    "prompt_preview": record["prompt_preview"][:240],
                    "complexity_score": record["complexity_score"],
                    "selected_tier": record["tier"],
                    "escalated": record.get("escalated", False),
                    "escalation_reason": record.get("escalation_reason"),
                    "fallback_used": record.get("fallback_used", False),
                    "explanation": record.get("explanation", []),
                },
            )
            await supabase_db.insert(
                "model_usage",
                {
                    "ai_request_id": ai_req["id"],
                    "organization_id": org_id,
                    "provider": record["provider"],
                    "model_id": record["model_id"],
                    "model_version": record.get("model_version"),
                    "input_tokens": record["input_tokens"],
                    "output_tokens": record["output_tokens"],
                    "latency_ms": record["latency_ms"],
                    "estimated_cost_usd": record["estimated_cost_usd"],
                    "cost_saved_usd": record["cost_saved_usd"],
                    "is_live_api": record.get("is_live_api", False),
                },
            )
            await supabase_db.insert(
                "energy_measurements",
                {
                    "organization_id": org_id,
                    "ai_request_id": ai_req["id"],
                    "provider": record["provider"],
                    "model_id": record["model_id"],
                    "hardware_info": record.get("hardware_info"),
                    "region_id": record.get("region_id", "us-east-1"),
                    "grid_carbon_intensity_gco2_kwh": record.get("grid_carbon_intensity_gco2_kwh", 365.0),
                    "energy_wh": record["energy_wh"],
                    "energy_kwh": record["energy_kwh"],
                    "baseline_energy_wh": record["baseline_energy_wh"],
                    "energy_saved_wh": record["energy_saved_wh"],
                    "co2_kg": record["co2_kg"],
                    "co2_saved_kg": record["co2_saved_kg"],
                    "measurement_type": record["measurement_type"],
                    "methodology": record["methodology"],
                    "uncertainty_pct": record["uncertainty_pct"],
                },
            )
            try:
                await supabase_db.insert(
                    "ai_request_measurements",
                    {
                        "organization_id": org_id,
                        "ai_request_id": ai_req["id"],
                        "provider": record["provider"],
                        "model_id": record["model_id"],
                        "model_version": record.get("model_version"),
                        "tier": record["tier"],
                        "input_tokens": record["input_tokens"],
                        "output_tokens": record["output_tokens"],
                        "request_duration_ms": record["latency_ms"],
                        "inference_energy_wh": record.get("inference_energy_wh", record["energy_wh"]),
                        "classifier_energy_wh": record.get("classifier_energy_wh", 0.0),
                        "escalation_energy_wh": record.get("escalation_energy_wh", 0.0),
                        "estimated_energy_kwh": record.get("estimated_energy_kwh", record["energy_kwh"]),
                        "measured_energy_kwh": record.get("measured_energy_kwh"),
                        "energy_wh": record["energy_wh"],
                        "energy_kwh": record["energy_kwh"],
                        "measurement_type": record["measurement_type"],
                        "methodology": record["methodology"],
                        "uncertainty_pct": record["uncertainty_pct"],
                    },
                )
                cmp = record.get("baseline_comparison")
                if cmp:
                    await supabase_db.insert(
                        "baseline_comparisons",
                        {
                            "organization_id": org_id,
                            "ai_request_id": ai_req["id"],
                            "baseline_model_id": cmp["baseline_model_id"],
                            "routed_model_id": cmp["routed_model_id"],
                            "routed_tier": cmp["routed_tier"],
                            "classifier_model": cmp["classifier_model"],
                            "escalated": cmp["escalated"],
                            "region_id": record.get("region_id", "us-east-1"),
                            "grid_carbon_intensity_gco2_kwh": record.get("grid_carbon_intensity_gco2_kwh", 365.0),
                            "before_energy_wh": cmp["before"]["energy_wh"],
                            "after_energy_wh": cmp["after"]["energy_wh"],
                            "before_co2_kg": cmp["before"]["co2_kg"],
                            "after_co2_kg": cmp["after"]["co2_kg"],
                            "co2_saved_kg": cmp["savings"]["co2_saved_kg"],
                            "reduction_pct": cmp["savings"]["reduction_pct"],
                            "before_cost_usd": cmp["before"]["cost_usd"],
                            "after_cost_usd": cmp["after"]["cost_usd"],
                            "cost_saved_usd": cmp["savings"]["cost_saved_usd"],
                            "measurement_type": cmp["measurement_type"],
                            "methodology": cmp["methodology"],
                            "assumptions": cmp["assumptions"],
                        },
                    )
            except Exception:
                pass
            await self.log_activity(org_id, user, "ecoprompt.executed", "ai_request", ai_req["id"])
            return

        state = _load_local()
        state["ai_requests"].insert(0, {**record, "organization_id": org_id, "user_id": user["id"]})
        state["ai_requests"] = state["ai_requests"][:200]
        if record.get("baseline_comparison"):
            state.setdefault("baseline_comparisons", []).insert(
                0,
                {
                    "id": f"cmp-{uuid.uuid4().hex[:8]}",
                    "organization_id": org_id,
                    "ai_request_id": record["id"],
                    "timestamp": record["timestamp"],
                    **record["baseline_comparison"],
                },
            )
            state["baseline_comparisons"] = state["baseline_comparisons"][:200]
        _save_local(state)
        await self.log_activity(org_id, user, "ecoprompt.executed", "ai_request", record["id"])

    async def record_scheduled_job(self, org_id: str, user: Dict[str, Any], job: Dict[str, Any]) -> None:
        if supabase_db.enabled:
            inserted = await supabase_db.insert(
                "scheduled_jobs",
                {
                    "organization_id": org_id,
                    "created_by": user["id"],
                    "job_name": job["job_name"],
                    "workload_type": job["workload_type"],
                    "kwh_demand": job["kwh_demand"],
                    "preferred_region": job["preferred_region"],
                    "recommended_region": job["recommended_region"],
                    "scheduled_time": job["scheduled_time"],
                    "carbon_intensity_gco2_kwh": job["carbon_intensity"],
                    "energy_saved_kwh": job["energy_saved_kwh"],
                    "co2_saved_kg": job["co2_saved_kg"],
                    "reduction_pct": job["reduction_pct"],
                    "data_residency": job["data_residency"],
                    "max_latency_ms": job["max_latency_ms"],
                    "priority": job["priority"],
                    "execution_mode": job["execution_mode"],
                    "status": job["status"],
                    "data_source": job["data_source"],
                    "data_mode": job["data_mode"],
                },
            )
            try:
                await supabase_db.insert(
                    "scheduling_recommendations",
                    {
                        "organization_id": org_id,
                        "scheduled_job_id": inserted["id"],
                        "created_by": user["id"],
                        "job_name": job["job_name"],
                        "workload_type": job["workload_type"],
                        "kwh_demand": job["kwh_demand"],
                        "preferred_region": job["preferred_region"],
                        "recommended_region": job["recommended_region"],
                        "scheduled_time": job["scheduled_time"],
                        "carbon_intensity_gco2_kwh": job["carbon_intensity"],
                        "baseline_co2_kg": job.get("baseline_co2_kg", 0.0),
                        "recommended_co2_kg": job.get("recommended_co2_kg", 0.0),
                        "energy_saved_kwh": job["energy_saved_kwh"],
                        "co2_saved_kg": job["co2_saved_kg"],
                        "reduction_pct": job["reduction_pct"],
                        "data_residency": job["data_residency"],
                        "max_latency_ms": job["max_latency_ms"],
                        "max_delay_hours": job.get("max_delay_hours", 12),
                        "allow_region_shift": job.get("allow_region_shift", True),
                        "priority": job["priority"],
                        "execution_mode": job["execution_mode"],
                        "cloud_executed": False,
                        "data_source": job["data_source"],
                        "data_mode": job["data_mode"],
                    },
                )
            except Exception:
                pass
            await self.log_activity(org_id, user, "greenroute.scheduled", "scheduled_job", inserted["id"])
            return

        state = _load_local()
        state["scheduled_jobs"].insert(0, {**job, "organization_id": org_id})
        state["scheduled_jobs"] = state["scheduled_jobs"][:200]
        _save_local(state)
        await self.log_activity(org_id, user, "greenroute.scheduled", "scheduled_job", job["id"])

    async def save_sustainability_report(
        self, org_id: str, user: Dict[str, Any], report: Dict[str, Any]
    ) -> Dict[str, Any]:
        if supabase_db.enabled:
            try:
                inserted = await supabase_db.insert(
                    "sustainability_reports",
                    {
                        "organization_id": org_id,
                        "created_by": user["id"],
                        "report_name": report["report_name"],
                        "date_range_preset": report.get("date_range_preset", "30d"),
                        "start_date": report.get("start_date"),
                        "end_date": report.get("end_date"),
                        "summary": report["summary"],
                        "export_format": report.get("export_format", "json"),
                    },
                )
                await self.log_activity(org_id, user, "report.exported", "sustainability_report", inserted["id"])
                return inserted
            except Exception:
                pass

        state = _load_local()
        rec = {
            "id": f"rep-{uuid.uuid4().hex[:8]}",
            "organization_id": org_id,
            "created_by": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            **report,
        }
        state.setdefault("sustainability_reports", []).insert(0, rec)
        state["sustainability_reports"] = state["sustainability_reports"][:50]
        _save_local(state)
        await self.log_activity(org_id, user, "report.exported", "sustainability_report", rec["id"])
        return rec

    async def log_activity(
        self, org_id: str, actor: Dict[str, Any], action: str, resource_type: str, resource_id: str
    ) -> None:
        if supabase_db.enabled:
            try:
                await supabase_db.insert(
                    "activity_logs",
                    {
                        "organization_id": org_id,
                        "actor_user_id": actor["id"],
                        "action": action,
                        "resource_type": resource_type,
                        "resource_id": resource_id,
                    },
                )
            except Exception:
                pass
            return

        state = _load_local()
        state["activity_logs"].insert(0, {
            "id": f"act-{uuid.uuid4().hex[:8]}",
            "organization_id": org_id,
            "actor_email": actor.get("email", ""),
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        state["activity_logs"] = state["activity_logs"][:100]
        _save_local(state)

    @staticmethod
    def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
        if not ts:
            return None
        try:
            dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None

    def _filter_by_date(
        self,
        items: List[Dict[str, Any]],
        range_preset: str = "30d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if range_preset == "all":
            return items
        now = datetime.now(timezone.utc)
        start_dt: Optional[datetime] = None
        end_dt: Optional[datetime] = None

        if range_preset == "today":
            start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif range_preset == "7d":
            start_dt = now - timedelta(days=7)
        elif range_preset == "30d":
            start_dt = now - timedelta(days=30)
        elif range_preset == "custom":
            if start_date:
                start_dt = self._parse_iso(start_date if "T" in start_date else f"{start_date}T00:00:00Z")
            if end_date:
                end_dt = self._parse_iso(end_date if "T" in end_date else f"{end_date}T23:59:59Z")

        filtered = []
        for item in items:
            dt = self._parse_iso(item.get("timestamp") or item.get("created_at"))
            if dt is None:
                filtered.append(item)
                continue
            if start_dt and dt < start_dt:
                continue
            if end_dt and dt > end_dt:
                continue
            filtered.append(item)
        return filtered

    async def get_org_dashboard(
        self,
        org_id: str,
        range_preset: str = "30d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        if supabase_db.enabled:
            reqs = await supabase_db.select(
                "ai_requests",
                {"organization_id": f"eq.{org_id}", "order": "created_at.desc", "limit": "200"},
            )
            usage = await supabase_db.select(
                "model_usage",
                {"organization_id": f"eq.{org_id}", "order": "created_at.desc", "limit": "200"},
            )
            energy = await supabase_db.select(
                "energy_measurements",
                {"organization_id": f"eq.{org_id}", "order": "created_at.desc", "limit": "200"},
            )
            jobs = await supabase_db.select(
                "scheduled_jobs",
                {"organization_id": f"eq.{org_id}", "order": "created_at.desc", "limit": "200"},
            )
            logs = await supabase_db.select(
                "activity_logs",
                {"organization_id": f"eq.{org_id}", "order": "created_at.desc", "limit": "20"},
            )
            usage_by_req = {u["ai_request_id"]: u for u in usage}
            energy_by_req = {e["ai_request_id"]: e for e in energy if e.get("ai_request_id")}
            prompts = []
            for r in reqs:
                u = usage_by_req.get(r["id"], {})
                e = energy_by_req.get(r["id"], {})
                prompts.append({
                    "id": r["id"],
                    "timestamp": r["created_at"],
                    "prompt_preview": r["prompt_preview"],
                    "tier": r["selected_tier"],
                    "provider": u.get("provider", "unknown"),
                    "model_id": u.get("model_id", "unknown"),
                    "complexity_score": float(r["complexity_score"]),
                    "input_tokens": int(u.get("input_tokens", 0)),
                    "output_tokens": int(u.get("output_tokens", 0)),
                    "latency_ms": float(u.get("latency_ms", 0)),
                    "region_id": e.get("region_id", "us-east-1"),
                    "grid_carbon_intensity_gco2_kwh": float(e.get("grid_carbon_intensity_gco2_kwh", 365.0)),
                    "energy_wh": float(e.get("energy_wh", 0)),
                    "baseline_energy_wh": float(e.get("baseline_energy_wh", e.get("energy_wh", 0))),
                    "energy_saved_wh": float(e.get("energy_saved_wh", 0)),
                    "co2_kg": float(e.get("co2_kg", 0)),
                    "co2_saved_kg": float(e.get("co2_saved_kg", 0)),
                    "cost_saved_usd": float(u.get("cost_saved_usd", 0)),
                    "measurement_type": e.get("measurement_type", "estimated"),
                    "uncertainty_pct": float(e.get("uncertainty_pct", 25.0)),
                })
            formatted_jobs = [
                {
                    "id": j["id"],
                    "timestamp": j["created_at"],
                    "job_name": j["job_name"],
                    "workload_type": j["workload_type"],
                    "region_name": j["recommended_region"],
                    "recommended_region": j["recommended_region"],
                    "scheduled_time": j["scheduled_time"],
                    "kwh_demand": float(j.get("kwh_demand", 0)),
                    "energy_saved_kwh": float(j["energy_saved_kwh"]),
                    "co2_saved_kg": float(j["co2_saved_kg"]),
                    "data_source": j["data_source"],
                    "data_mode": j["data_mode"],
                    "status": j["status"],
                }
                for j in jobs
            ]
        else:
            state = _load_local()
            prompts = [r for r in state["ai_requests"] if r["organization_id"] == org_id]
            formatted_jobs = [j for j in state["scheduled_jobs"] if j["organization_id"] == org_id]
            logs = [l for l in state["activity_logs"] if l["organization_id"] == org_id][:20]

        prompts = self._filter_by_date(prompts, range_preset, start_date, end_date)
        formatted_jobs = self._filter_by_date(formatted_jobs, range_preset, start_date, end_date)

        prompt_consumed_kwh = sum(p.get("energy_wh", 0.0) for p in prompts) / 1000.0
        prompt_energy_saved_kwh = sum(p.get("energy_saved_wh", 0.0) for p in prompts) / 1000.0
        prompt_co2_saved_kg = sum(p.get("co2_saved_kg", 0.0) for p in prompts)
        prompt_cost_usd = sum(p.get("cost_saved_usd", 0.0) for p in prompts)

        job_energy_kwh = sum(j.get("energy_saved_kwh", 0.0) for j in formatted_jobs)
        job_co2_kg = sum(j.get("co2_saved_kg", 0.0) for j in formatted_jobs)

        total_electricity_kwh = round(prompt_consumed_kwh, 6)
        total_energy_saved_kwh = round(prompt_energy_saved_kwh + job_energy_kwh, 4)
        total_co2_saved_kg = round(prompt_co2_saved_kg + job_co2_kg, 4)
        total_cost_saved_usd = round(prompt_cost_usd + job_energy_kwh * 0.089, 4)

        light_count = sum(1 for p in prompts if p.get("tier") in ("small", "lightweight"))
        medium_count = sum(1 for p in prompts if p.get("tier") == "medium")
        large_count = sum(1 for p in prompts if p.get("tier") in ("large", "advanced"))
        total_prompts = light_count + medium_count + large_count
        eco_route_rate = round(((light_count + medium_count) / total_prompts) * 100, 1) if total_prompts > 0 else 0.0

        before_prompt_wh = sum(p.get("baseline_energy_wh", p.get("energy_wh", 0.0)) for p in prompts)
        after_prompt_wh = sum(p.get("energy_wh", 0.0) for p in prompts)
        classifier_wh = sum(p.get("classifier_energy_wh", 0.0) for p in prompts)
        escalation_wh = sum(p.get("escalation_energy_wh", 0.0) for p in prompts)

        before_prompt_co2_g = sum(
            (p.get("baseline_co2_kg") * 1000.0)
            if p.get("baseline_co2_kg") is not None
            else (p.get("baseline_energy_wh", 0.0) / 1000.0) * p.get("grid_carbon_intensity_gco2_kwh", 365.0)
            for p in prompts
        )
        after_prompt_co2_g = sum(p.get("co2_kg", 0.0) * 1000.0 for p in prompts)
        saved_prompt_co2_g = max(0.0, before_prompt_co2_g - after_prompt_co2_g)
        co2_reduction_pct = round((saved_prompt_co2_g / before_prompt_co2_g) * 100, 1) if before_prompt_co2_g > 0 else 0.0

        measurement_breakdown = {
            "measured": sum(1 for p in prompts if p.get("measurement_type") == "measured"),
            "estimated": sum(1 for p in prompts if p.get("measurement_type") == "estimated"),
            "simulated_demo": sum(1 for p in prompts if p.get("measurement_type") == "simulated_demo"),
        }

        # 8. Model energy comparison
        model_stats: Dict[str, Dict[str, Any]] = {}
        for p in prompts:
            mid = p.get("model_id") or "unknown"
            if mid not in model_stats:
                model_stats[mid] = {
                    "model_id": mid,
                    "tier": p.get("tier", "unknown"),
                    "requests": 0,
                    "energy_wh": 0.0,
                    "baseline_energy_wh": 0.0,
                    "co2_g": 0.0,
                    "tokens": 0,
                }
            st = model_stats[mid]
            st["requests"] += 1
            st["energy_wh"] = round(st["energy_wh"] + float(p.get("energy_wh", 0.0)), 4)
            st["baseline_energy_wh"] = round(st["baseline_energy_wh"] + float(p.get("baseline_energy_wh", 0.0)), 4)
            st["co2_g"] = round(st["co2_g"] + float(p.get("co2_kg", 0.0)) * 1000.0, 4)
            st["tokens"] += int(p.get("input_tokens", 0)) + int(p.get("output_tokens", 0))

        # 9. Carbon emissions & savings by region (from both AI requests and GreenRoute jobs)
        region_map: Dict[str, Dict[str, Any]] = {}
        for p in prompts:
            rid = p.get("region_id") or "us-east-1"
            entry = region_map.setdefault(rid, {"region": rid, "co2_emitted_g": 0.0, "co2_saved_kg": 0.0, "requests": 0})
            entry["co2_emitted_g"] = round(entry["co2_emitted_g"] + float(p.get("co2_kg", 0.0)) * 1000.0, 4)
            entry["co2_saved_kg"] = round(entry["co2_saved_kg"] + float(p.get("co2_saved_kg", 0.0)), 6)
            entry["requests"] += 1
        for j in formatted_jobs:
            rname = j.get("region_name") or j.get("recommended_region") or "Unknown"
            entry = region_map.setdefault(rname, {"region": rname, "co2_emitted_g": 0.0, "co2_saved_kg": 0.0, "requests": 0})
            entry["co2_saved_kg"] = round(entry["co2_saved_kg"] + float(j.get("co2_saved_kg", 0.0)), 3)

        # 10. Historical sustainability trends grouped by day
        day_buckets: Dict[str, Dict[str, Any]] = {}
        for p in prompts:
            dt = self._parse_iso(p.get("timestamp"))
            day_key = dt.strftime("%Y-%m-%d") if dt else "Unknown"
            b = day_buckets.setdefault(
                day_key,
                {
                    "day": day_key,
                    "energy_consumed_kwh": 0.0,
                    "energy_saved_kwh": 0.0,
                    "co2_saved_kg": 0.0,
                    "before_co2_g": 0.0,
                    "after_co2_g": 0.0,
                },
            )
            b["energy_consumed_kwh"] = round(b["energy_consumed_kwh"] + float(p.get("energy_wh", 0.0)) / 1000.0, 6)
            b["energy_saved_kwh"] = round(b["energy_saved_kwh"] + float(p.get("energy_saved_wh", 0.0)) / 1000.0, 6)
            b["co2_saved_kg"] = round(b["co2_saved_kg"] + float(p.get("co2_saved_kg", 0.0)), 6)
            b_co2_g = (
                float(p.get("baseline_co2_kg", 0.0)) * 1000.0
                if p.get("baseline_co2_kg") is not None
                else (float(p.get("baseline_energy_wh", 0.0)) / 1000.0) * float(p.get("grid_carbon_intensity_gco2_kwh", 365.0))
            )
            b["before_co2_g"] = round(b["before_co2_g"] + b_co2_g, 4)
            b["after_co2_g"] = round(b["after_co2_g"] + float(p.get("co2_kg", 0.0)) * 1000.0, 4)

        for j in formatted_jobs:
            dt = self._parse_iso(j.get("timestamp"))
            day_key = dt.strftime("%Y-%m-%d") if dt else "Unknown"
            b = day_buckets.setdefault(
                day_key,
                {
                    "day": day_key,
                    "energy_consumed_kwh": 0.0,
                    "energy_saved_kwh": 0.0,
                    "co2_saved_kg": 0.0,
                    "before_co2_g": 0.0,
                    "after_co2_g": 0.0,
                },
            )
            b["energy_saved_kwh"] = round(b["energy_saved_kwh"] + float(j.get("energy_saved_kwh", 0.0)), 4)
            b["co2_saved_kg"] = round(b["co2_saved_kg"] + float(j.get("co2_saved_kg", 0.0)), 4)

        trend_series = sorted(day_buckets.values(), key=lambda x: x["day"]) or [
            {
                "day": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "energy_consumed_kwh": 0.0,
                "energy_saved_kwh": 0.0,
                "co2_saved_kg": 0.0,
                "before_co2_g": 0.0,
                "after_co2_g": 0.0,
            }
        ]

        return {
            "date_filter": {
                "range_preset": range_preset,
                "start_date": start_date,
                "end_date": end_date,
            },
            "kpis": {
                "total_electricity_kwh": total_electricity_kwh,
                "total_energy_saved_kwh": total_energy_saved_kwh,
                "total_co2_saved_kg": total_co2_saved_kg,
                "total_cost_saved_usd": total_cost_saved_usd,
                "eco_route_rate_pct": eco_route_rate,
                "trees_equivalent": round(total_co2_saved_kg / 21.77, 2),
                "total_prompts_routed": total_prompts,
                "scheduled_jobs_count": len(formatted_jobs),
            },
            "before_vs_after": {
                "before_energy_wh": round(before_prompt_wh, 4),
                "after_energy_wh": round(after_prompt_wh, 4),
                "classifier_energy_wh": round(classifier_wh, 4),
                "escalation_energy_wh": round(escalation_wh, 4),
                "before_co2_g": round(before_prompt_co2_g, 4),
                "after_co2_g": round(after_prompt_co2_g, 4),
                "saved_co2_g": round(saved_prompt_co2_g, 4),
                "before_co2_kg": round(before_prompt_co2_g / 1000.0, 6),
                "after_co2_kg": round(after_prompt_co2_g / 1000.0, 6),
                "saved_co2_kg": round(saved_prompt_co2_g / 1000.0, 6),
                "reduction_pct": co2_reduction_pct,
            },
            "measurement_breakdown": measurement_breakdown,
            "model_split": [
                {"name": "Small (Flash-Lite)", "value": light_count, "color": "#10b981"},
                {"name": "Medium (Flash)", "value": medium_count, "color": "#38bdf8"},
                {"name": "Large (Pro)", "value": large_count, "color": "#a78bfa"},
            ],
            "model_energy_comparison": list(model_stats.values()),
            "trend_series": trend_series,
            "region_breakdown": list(region_map.values()),
            "recent_prompts": prompts[:15],
            "recent_jobs": formatted_jobs[:15],
            "activity_logs": logs[:12],
        }


repo = TenantRepository()
