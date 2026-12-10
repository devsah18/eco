import re
import time
from typing import Optional, Dict, Any, Tuple
import httpx

from config import settings


INADEQUATE_PATTERNS = [
    r"\bi am unable to\b",
    r"\bi cannot answer\b",
    r"\binsufficient information\b",
    r"\bi don't have enough context\b",
    r"\bnot sure how to\b",
]


def is_response_adequate(prompt: str, answer: str) -> Tuple[bool, str]:
    clean = (answer or "").strip()
    if len(clean) < 25:
        return False, "Lightweight model response was too brief (<25 chars)."
    lower = clean.lower()
    for pat in INADEQUATE_PATTERNS:
        if re.search(pat, lower):
            return False, "Lightweight model indicated uncertainty or inability to complete."
    # If prompt asks for code/implementation and response has no code indicators
    if re.search(r"\b(write|implement|code|function|script|sql)\b", prompt.lower()):
        if "```" not in clean and "def " not in clean and "function " not in clean and "SELECT " not in clean.upper():
            if len(clean) < 120:
                return False, "Code generation requested but lightweight output lacked structured implementation."
    return True, "Quality check passed."


async def _call_openai(prompt: str, model_id: str, tier: str) -> Dict[str, Any]:
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not configured on the backend.")

    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_id,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are GreenCompute EcoPrompt, a precise, helpful, and energy-conscious AI assistant.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 350 if tier == "small" else 650 if tier == "medium" else 1024,
                "temperature": 0.3,
            },
        )
    latency_ms = (time.perf_counter() - start) * 1000.0
    if resp.status_code != 200:
        raise RuntimeError(f"OpenAI API error ({resp.status_code}): {resp.text[:250]}")

    data = resp.json()
    usage = data.get("usage", {})
    answer = data["choices"][0]["message"]["content"]
    return {
        "provider": "openai",
        "model_id": model_id,
        "answer": answer,
        "input_tokens": int(usage.get("prompt_tokens", max(10, len(prompt.split()) * 2))),
        "output_tokens": int(usage.get("completion_tokens", max(20, len(answer.split()) * 2))),
        "latency_ms": round(latency_ms, 2),
        "is_live_api": True,
        "response_mode": "live_ai",
    }


async def _call_gemini(prompt: str, model_id: str, tier: str) -> Dict[str, Any]:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured on the backend.")

    start = time.perf_counter()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(
            url,
            headers={
                "x-goog-api-key": settings.GEMINI_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "maxOutputTokens": 350 if tier == "small" else 650 if tier == "medium" else 1024,
                    "temperature": 0.3,
                },
            },
        )
    latency_ms = (time.perf_counter() - start) * 1000.0
    if resp.status_code != 200:
        raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text[:250]}")

    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        block_reason = (data.get("promptFeedback") or {}).get("blockReason")
        raise RuntimeError(
            f"Gemini API returned no candidates{f' (blockReason: {block_reason})' if block_reason else ''}."
        )
    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "".join(p.get("text", "") for p in parts).strip()
    if not answer:
        finish_reason = candidates[0].get("finishReason", "unknown")
        raise RuntimeError(f"Gemini API returned empty content (finishReason: {finish_reason}).")
    usage = data.get("usageMetadata", {})
    return {
        "provider": "gemini",
        "model_id": model_id,
        "answer": answer,
        "input_tokens": int(usage.get("promptTokenCount", max(10, len(prompt.split()) * 2))),
        "output_tokens": int(usage.get("candidatesTokenCount", max(20, len(answer.split()) * 2))),
        "latency_ms": round(latency_ms, 2),
        "is_live_api": True,
        "response_mode": "live_ai",
    }


def _build_simulated_demo_response(prompt: str, model_id: str, provider: str, tier: str) -> Dict[str, Any]:
    est_in = max(8, int(len(prompt.split()) * 1.4))
    est_out = 75 if tier == "small" else 140 if tier == "medium" else 220
    answer = (
        f"[SIMULATED DEMO MODE — No live {provider.upper()} API key configured on backend]\n\n"
        f"Routing Decision: Selected `{model_id}` (application tier: `{tier}`).\n"
        f"To receive real generative completions from {provider.upper()}, configure "
        f"`{'OPENAI_API_KEY' if provider == 'openai' else 'GEMINI_API_KEY'}` in `backend/.env`.\n\n"
        f"Demo Summary for prompt: \"{prompt.strip()[:180]}\""
    )
    return {
        "provider": provider,
        "model_id": model_id,
        "answer": answer,
        "input_tokens": est_in,
        "output_tokens": est_out,
        "latency_ms": 38.0 if tier == "small" else 64.0 if tier == "medium" else 105.0,
        "is_live_api": False,
        "response_mode": "simulated_demo",
    }


def _select_model_for_provider(prov: str, tier: str, rules: Dict[str, Any]) -> str:
    if prov == "gemini":
        if tier == "small":
            return rules.get("gemini_small_model", settings.GEMINI_SMALL_MODEL)
        if tier == "medium":
            return rules.get("gemini_medium_model", settings.GEMINI_MEDIUM_MODEL)
        return rules.get("gemini_large_model", settings.GEMINI_LARGE_MODEL)
    # openai
    if tier in ("small", "medium"):
        return rules.get("openai_light_model", settings.OPENAI_LIGHT_MODEL)
    return rules.get("openai_adv_model", settings.OPENAI_ADV_MODEL)


async def execute_routed_prompt(
    *,
    prompt: str,
    tier: str,
    rules: Dict[str, Any],
) -> Dict[str, Any]:
    preferred = rules.get("preferred_provider", "gemini")
    enable_escalation = bool(rules.get("enable_quality_escalation", True))

    attempts: list[str] = []
    if preferred == "openai" and settings.OPENAI_API_KEY:
        attempts.append("openai")
        if settings.GEMINI_API_KEY:
            attempts.append("gemini")
    elif preferred == "gemini" and settings.GEMINI_API_KEY:
        attempts.append("gemini")
        if settings.OPENAI_API_KEY:
            attempts.append("openai")
    else:
        if settings.GEMINI_API_KEY:
            attempts.append("gemini")
        if settings.OPENAI_API_KEY:
            attempts.append("openai")

    errors: list[str] = []
    escalated = False
    escalation_reason = None
    fallback_used = False
    attempts_log: list[Dict[str, Any]] = []

    for idx, prov in enumerate(attempts):
        model_id = _select_model_for_provider(prov, tier, rules)
        try:
            res = await (_call_openai(prompt, model_id, tier) if prov == "openai" else _call_gemini(prompt, model_id, tier))
            attempts_log.append({
                "stage": "initial",
                "provider": res["provider"],
                "model_id": res["model_id"],
                "tier": tier,
                "input_tokens": res["input_tokens"],
                "output_tokens": res["output_tokens"],
                "latency_ms": res["latency_ms"],
                "is_live_api": True,
            })
            if idx > 0:
                fallback_used = True

            # Quality check & escalation if small/medium model output is inadequate
            if tier in ("small", "medium") and enable_escalation:
                ok, reason = is_response_adequate(prompt, res["answer"])
                if not ok:
                    next_tier = "medium" if tier == "small" else "large"
                    adv_model = _select_model_for_provider(prov, next_tier, rules)
                    escalated = True
                    escalation_reason = reason
                    esc_res = await (
                        _call_openai(prompt, adv_model, next_tier)
                        if prov == "openai"
                        else _call_gemini(prompt, adv_model, next_tier)
                    )
                    attempts_log.append({
                        "stage": "escalated",
                        "provider": esc_res["provider"],
                        "model_id": esc_res["model_id"],
                        "tier": next_tier,
                        "input_tokens": esc_res["input_tokens"],
                        "output_tokens": esc_res["output_tokens"],
                        "latency_ms": esc_res["latency_ms"],
                        "is_live_api": True,
                    })
                    res = esc_res
                    tier = next_tier

            total_in = sum(a["input_tokens"] for a in attempts_log)
            total_out = sum(a["output_tokens"] for a in attempts_log)
            total_lat = round(sum(a["latency_ms"] for a in attempts_log), 2)
            escalation_overhead = [a for a in attempts_log if a["stage"] == "initial"] if escalated else []

            return {
                **res,
                "final_tier": tier,
                "escalated": escalated,
                "escalation_reason": escalation_reason,
                "fallback_used": fallback_used,
                "provider_errors": errors,
                "attempts": attempts_log,
                "escalation_overhead": escalation_overhead,
                "total_input_tokens": total_in,
                "total_output_tokens": total_out,
                "total_latency_ms": total_lat,
            }
        except Exception as exc:
            errors.append(f"{prov}: {str(exc)}")

    demo_prov = "openai" if preferred == "openai" else "gemini"
    demo_model = _select_model_for_provider(demo_prov, tier, rules)
    sim = _build_simulated_demo_response(prompt, demo_model, demo_prov, tier)
    sim_attempt = {
        "stage": "simulated_demo",
        "provider": demo_prov,
        "model_id": demo_model,
        "tier": tier,
        "input_tokens": sim["input_tokens"],
        "output_tokens": sim["output_tokens"],
        "latency_ms": sim["latency_ms"],
        "is_live_api": False,
    }
    return {
        **sim,
        "final_tier": tier,
        "escalated": False,
        "escalation_reason": None,
        "fallback_used": bool(errors),
        "provider_errors": errors,
        "attempts": [sim_attempt],
        "escalation_overhead": [],
        "total_input_tokens": sim["input_tokens"],
        "total_output_tokens": sim["output_tokens"],
        "total_latency_ms": sim["latency_ms"],
    }
