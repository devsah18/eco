# GreenCompute 2.0 — Production Security Checklist

- [x] **Backend-Only Secrets:** `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ELECTRICITY_MAPS_API_KEY`, `WATTTIME_*`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET` are never exposed in frontend code or `localStorage`.
- [x] **JWT Verification & Session Handling:** Backend validates Supabase Bearer tokens via `SUPABASE_JWT_SECRET` or `/auth/v1/user`.
- [x] **Multi-Tenant Isolation:** Backend verifies organization membership (`organization_members`) and RBAC role (`owner`, `admin`, `member`, `viewer`) on every request; frontend-supplied `org_id` headers are never trusted without server-side membership verification.
- [x] **Database RLS:** All 11 Supabase PostgreSQL tables have RLS enabled with `is_org_member` / `has_org_role` policies.
- [x] **Rate Limiting:** Sliding-window rate limiter (`RATE_LIMIT_PER_MINUTE`) enforced globally across FastAPI endpoints.
- [x] **Strict CORS:** Configured via `CORS_ORIGINS` environment variable.
- [x] **Input Validation:** Pydantic v2 schemas validate all payloads (prompt bounds, kWh ranges, residency enums, role enums).
- [x] **Audit Logging:** Organization actions (`organization.created`, `routing_rules.updated`, `member.invited`, `ecoprompt.executed`, `greenroute.scheduled`) are recorded in `activity_logs`.
