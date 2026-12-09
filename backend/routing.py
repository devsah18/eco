import re
from typing import Dict, Any, List
from config import settings

DEFAULT_ROUTING_RULES: Dict[str, Any] = {
    "complexity_threshold": 0.45,
    "enable_quality_escalation": True,
    "preferred_provider": "auto",  # auto | openai | gemini
    "openai_light_model": settings.OPENAI_LIGHT_MODEL,
    "openai_adv_model": settings.OPENAI_ADV_MODEL,
    "gemini_light_model": settings.GEMINI_LIGHT_MODEL,
    "gemini_adv_model": settings.GEMINI_ADV_MODEL,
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
    threshold = float(active_rules["complexity_threshold"])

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

    tier = "advanced" if complexity_score >= threshold else "lightweight"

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

    confidence = round(min(0.98, 0.72 + abs(complexity_score - threshold) * 0.55), 2)

    return {
        "tier": tier,
        "complexity_score": complexity_score,
        "threshold": threshold,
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
