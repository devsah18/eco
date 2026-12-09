# GreenCompute 2.0 — Production Deployment Guide

## Architecture
- **Frontend:** React + Vite + Tailwind CSS + Recharts (hosted on **Vercel**)
- **Backend:** Python FastAPI + Uvicorn (hosted on **Render** or **Railway**)
- **Database & Auth:** **Supabase** hosted PostgreSQL + Supabase Auth (with Row Level Security)

## 1. Supabase Setup
1. Create a Supabase project.
2. Run [001_initial_schema.sql](file:///c:/Users/Dev/website/supabase/migrations/001_initial_schema.sql) in the Supabase SQL Editor.
3. Enable Email/Password authentication in **Authentication → Providers**.
4. Copy `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET`.

## 2. Backend Deployment (Render / Railway)
1. Connect your GitHub repository and set root directory to `backend/`.
2. Use `backend/render.yaml` or `backend/Dockerfile`.
3. Configure all environment variables from `backend/.env.example`.
4. Set `CORS_ORIGINS` to your production Vercel URL (e.g. `https://greencompute.vercel.app`).
5. Verify health check at `https://<your-backend-domain>/api/health`.

## 3. Frontend Deployment (Vercel)
1. Import your repository in Vercel and set root directory to `frontend/`.
2. Build command: `npm run build` | Output directory: `dist`.
3. Set environment variables from `frontend/.env.example`:
   - `VITE_API_BASE_URL=https://<your-backend-domain>`
   - `VITE_SUPABASE_URL=<your-supabase-url>`
   - `VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>`
4. `frontend/vercel.json` handles SPA routing rewrites automatically.
