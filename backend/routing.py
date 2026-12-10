import json
import re
import time
from typing import Dict, Any, List, Optional
import httpx

from config import settings

DEFAULT_ROUTING_RULES: Dict[str, Any] = {
    "small_threshold": 0.18,
    "complexity_threshold": 0.55,  # >= complexity_threshold routes to Large (Pro)
    "enable_quality_escalation": True,
    "preferred_provider": "gemini",  # gemini | openai | auto
    "gemini_classifier_model": settings.GEMINI_CLASSIFIER_MODEL,
    "gemini_small_model": settings.GEMINI_SMALL_MODEL,
    "gemini_medium_model": settings.GEMINI_MEDIUM_MODEL,
    "gemini_large_model": settings.GEMINI_LARGE_MODEL,
    "baseline_large_model": settings.BASELINE_LARGE_MODEL,
    "openai_light_model": settings.OPENAI_LIGHT_MODEL,
    "openai_adv_model": settings.OPENAI_ADV_MODEL,
}

REASONING_PATTERNS = [
    r"\b(why|explain in depth|compare and contrast|trade-?offs?|evaluate|critique|strategy|roadmap|analyze)\b",
    r"\b(architect|architecture|distributed|microservice|kubernetes|terraform|system design)\b",
    r"\b(compliance|ghg protocol|scope 3|life cycle assessment|legal|financial model|audit)\b",
]

CODING_PATTERNS = [
    r"```",
    r"\b(def |class |function |const |import |select |from |async |await )\b",
    r"\b(python|typescript|javascript|react|fastapi|sql|rust|c\+\+|docker|graphql|refactor|debug|unit test)\b",
]

MATH_PATTERNS = [
    r"\b(prove|proof|theorem|derive|integral|derivative|matrix|eigenvalue|probability|stochastic|optimize|optimization)\b",
    r"\b(algorithm|time complexity|big-o|o\(n|dynamic programming|linear programming|differential equation)\b",
    r"[=+\-*/^]{2,}|∑|∫|√",
]

CONTEXT_PATTERNS = [
    r"\b(based on the following|given the context|document below|transcript|codebase|multi-step|step by step)\b",
]

SIMPLE_PATTERNS = [
    r"^(what is|who is|when did|where is|define|meaning of|translate|summarize|list \d+)\b",
    r"\b(hello|hi|hey|thanks|thank you|capital of|synonym|antonym|in one sentence|tldr|briefly)\b",
]


def analyze_prompt_complexity(prompt: str, rules: Dict[str, Any] | None = None) -> Dict[str, Any]:
    active_rules = {**DEFAULT_ROUTING_RULES, **(rules or {})}
    small_thresh = float(active_rules.get("small_threshold", 0.32))
    large_thresh = float(active_rules.get("complexity_threshold", 0.60))

    text = prompt.strip()
    lower = text.lower()
    words = text.split()
    word_count = len(words)
    char_count = len(text)

    # 1. Prompt length (0.0 - 0.25)
    if word_count >= 60 or char_count >= 400:
        length_score = 0.25
    elif word_count >= 25:
        length_score = 0.14
    elif word_count >= 12:
        length_score = 0.07
    else:
        length_score = 0.02

    # 2. Reasoning requirements (0.0 - 0.25)
    reasoning_hits = sum(1 for p in REASONING_PATTERNS if re.search(p, lower))
    reasoning_score = min(0.25, reasoning_hits * 0.13)

    # 3. Coding requirements (0.0 - 0.25)
    coding_hits = sum(1 for p in CODING_PATTERNS if re.search(p, lower))
    coding_score = min(0.25, coding_hits * 0.14)

    # 4. Mathematical complexity (0.0 - 0.20)
    math_hits = sum(1 for p in MATH_PATTERNS if re.search(p, lower))
    math_score = min(0.20, math_hits * 0.12)

    # 5. Context requirements (0.0 - 0.15)
    context_hits = sum(1 for p in CONTEXT_PATTERNS if re.search(p, lower))
    multi_part = text.count("?") >= 2 or text.count("\n") >= 2
    context_score = min(0.15, context_hits * 0.10 + (0.08 if multi_part else 0.0))

    # 6. Expected response quality / depth (0.0 - 0.15)
    quality_keywords = bool(
        re.search(r"\b(production|enterprise|comprehensive|detailed|security|scalable|complete)\b", lower)
    )
    quality_score = 0.15 if quality_keywords else (0.08 if word_count > 30 else 0.03)

    # 7. Simple intent discount
    simple_hits = sum(1 for p in SIMPLE_PATTERNS if re.search(p, lower))
    simple_discount = 0.18 if (simple_hits >= 1 and coding_hits == 0 and math_hits == 0 and word_count <= 25) else 0.0

    raw_score = (
        length_score
        + reasoning_score
        + coding_score
        + math_score
        + context_score
        + quality_score
        - simple_discount
    )
    complexity_score = round(max(0.05, min(0.99, raw_score)), 2)

    if complexity_score >= large_thresh:
        tier = "large"
    elif complexity_score >= small_thresh:
        tier = "medium"
    else:
        tier = "small"

    explanations: List[str] = []
    if length_score >= 0.14:
        explanations.append(f"Extended prompt length ({word_count} words)")
    else:
        explanations.append(f"Concise query ({word_count} words)")

    if reasoning_score > 0:
        explanations.append("Analytical or architectural reasoning detected")
    if coding_score > 0:
        explanations.append("Software engineering / code generation required")
    if math_score > 0:
        explanations.append("Mathematical or algorithmic complexity detected")
    if context_score > 0:
        explanations.append("Multi-part or context-heavy instructions")
    if quality_score >= 0.12:
        explanations.append("High-rigor / production-grade output expected")
    if simple_discount > 0:
        explanations.append("Direct factual, definition, or summary intent")

    nearest = min(abs(complexity_score - small_thresh), abs(complexity_score - large_thresh))
    confidence = round(min(0.98, 0.72 + nearest * 0.55), 2)

    return {
        "tier": tier,
        "tier_note": "Application routing tier (small/medium/large); not an official Gemini naming tier.",
        "classifier_source": "deterministic_analyzer",
        "complexity_score": complexity_score,
        "small_threshold": small_thresh,
        "threshold": large_thresh,
        "confidence": confidence,
        "explanation": explanations,
        "dimensions": {
            "prompt_length": round(length_score, 2),
            "reasoning_requirements": round(reasoning_score, 2),
            "coding_requirements": round(coding_score, 2),
            "mathematical_complexity": round(math_score, 2),
            "context_requirements": round(context_score, 2),
            "expected_response_quality": round(quality_score, 2),
        },
    }


async def classify_prompt_smart(prompt: str, rules: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Uses Gemini Flash-Lite structured JSON output as the prompt classifier when GEMINI_API_KEY
    is configured; falls back cleanly to the deterministic multi-factor analyzer otherwise.
    Always records classifier token usage, latency, and live/fallback status so classifier
    energy can be accounted for in the total request footprint.
    """
    det_start = time.perf_counter()
    base = analyze_prompt_complexity(prompt, rules)
    det_latency_ms = round((time.perf_counter() - det_start) * 1000.0, 2)

    active_rules = {**DEFAULT_ROUTING_RULES, **(rules or {})}
    classifier_model = active_rules.get("gemini_classifier_model", settings.GEMINI_CLASSIFIER_MODEL)

    classifier_telemetry: Dict[str, Any] = {
        "model_id": classifier_model if settings.GEMINI_API_KEY else "deterministic_analyzer",
        "provider": "deterministic_analyzer",
        "input_tokens": 0,
        "output_tokens": 0,
        "latency_ms": det_latency_ms,
        "is_live_api": False,
        "error": None,
    }

    if not settings.GEMINI_API_KEY:
        base["classifier_telemetry"] = classifier_telemetry
        return base

    system_instruction = (
        "Classify the user prompt into one of three task complexity categories: 'small', 'medium', or 'large'. "
        "small = simple factual, definition, translation, greeting, or short summary. "
        "medium = moderate multi-sentence explanation, comparison, or standard coding help. "
        "large = complex architecture, deep multi-step reasoning, algorithms, proofs, or production code. "
        "Return JSON with keys: tier ('small'|'medium'|'large'), complexity_score (0.0-1.0), "
        "task_category (short string), reason (short string)."
    )

    api_start = time.perf_counter()
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{classifier_model}:generateContent"
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": f"{system_instruction}\n\nPrompt: {prompt}"}]}],
                    "generationConfig": {
                        "responseMimeType": "application/json",
                        "temperature": 0.0,
                        "maxOutputTokens": 120,
                    },
                },
            )
        api_latency_ms = round((time.perf_counter() - api_start) * 1000.0, 2)
        if resp.status_code == 200:
            data = resp.json()
            usage = data.get("usageMetadata", {})
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            in_tok = int(usage.get("promptTokenCount", max(12, len(prompt.split()) + 45)))
            out_tok = int(usage.get("candidatesTokenCount", max(10, len(raw_text.split()) * 2)))
            classifier_telemetry = {
                "model_id": classifier_model,
                "provider": "gemini",
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "latency_ms": api_latency_ms,
                "is_live_api": True,
                "error": None,
            }
            parsed = json.loads(raw_text)
            tier = parsed.get("tier")
            if tier in ("small", "medium", "large"):
                base["tier"] = tier
                if isinstance(parsed.get("complexity_score"), (int, float)):
                    base["complexity_score"] = round(max(0.05, min(0.99, float(parsed["complexity_score"]))), 2)
                if parsed.get("task_category"):
                    base["task_category"] = str(parsed["task_category"])
                if parsed.get("reason"):
                    base["explanation"] = [str(parsed["reason"])] + base["explanation"][:3]
                base["classifier_source"] = f"gemini_structured_json ({classifier_model})"
        else:
            classifier_telemetry["latency_ms"] = api_latency_ms
            classifier_telemetry["error"] = f"Gemini classifier HTTP {resp.status_code}: {resp.text[:160]}"
    except Exception as exc:
        classifier_telemetry["latency_ms"] = round((time.perf_counter() - api_start) * 1000.0, 2)
        classifier_telemetry["error"] = f"Gemini classifier error: {str(exc)[:160]}"

    base["classifier_telemetry"] = classifier_telemetry
    return base
