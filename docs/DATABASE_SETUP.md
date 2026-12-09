# GreenCompute 2.0 — Database & RLS Setup Guide

## Tables Created by `supabase/migrations/001_initial_schema.sql`
1. `profiles`
2. `organizations`
3. `organization_members` (`owner`, `admin`, `member`, `viewer`)
4. `projects`
5. `ai_requests`
6. `model_usage`
7. `energy_measurements`
8. `carbon_intensity_records`
9. `scheduled_jobs`
10. `activity_logs`
11. `subscriptions`

## Row Level Security (RLS)
All tenant-scoped tables enable RLS and enforce membership via `public.is_org_member(organization_id)` and `public.has_org_role(organization_id, allowed_roles)`.
The FastAPI backend uses `SUPABASE_SERVICE_ROLE_KEY` exclusively on the server and independently verifies organization membership and RBAC roles before reading or writing any tenant data.
