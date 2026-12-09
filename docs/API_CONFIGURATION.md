# GreenCompute 2.0 — API & Provider Configuration Guide

## AI Model Providers (Backend Only)
Set either or both keys in `backend/.env`:
- `OPENAI_API_KEY`: Enables OpenAI `/v1/chat/completions` routing (`gpt-4o-mini` / `gpt-4o` by default).
- `GEMINI_API_KEY`: Enables Google Gemini `generateContent` routing (`gemini-2.5-flash` / `gemini-2.5-pro` by default).

Administrators can customize model identifiers and complexity thresholds per organization in **Settings → Model & Routing Rules**.

## Live Carbon-Intensity Providers (Backend Only)
Set either provider in `backend/.env`:
- `ELECTRICITY_MAPS_API_KEY`: Enables live `gCO2e/kWh`, 24h forecasts, and renewable percentage via Electricity Maps API v3.
- `WATTTIME_USERNAME` & `WATTTIME_PASSWORD`: Enables marginal emissions (`co2_moer`) via WattTime API v3.

Responses are cached for `CARBON_CACHE_TTL_SECONDS` (default `600` seconds) with automatic HTTP 429 rate-limit backoff. When no credentials are set, GreenRoute explicitly labels all readings as `Simulated Demo Baseline`.
