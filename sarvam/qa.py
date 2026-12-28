"""'Ask aloud' voice Q&A: Dictate (Saaras fallback) -> 105B (Token Factory fallback) -> Bulbul v4-flash reply."""

from __future__ import annotations

import json
import os
from io import BytesIO
from pathlib import Path
from typing import Any, Tuple

import httpx

from finance.schema import PolicySchema, VerdictResult
from sarvam.cache import DEFAULT_CACHE_DIR
from sarvam.i18n import get_language, translate_text
from sarvam.voice import synthesize_audio

STT_MODEL = "saaras:v4"
QA_MODEL = "sarvam-105b-conversations"
TOKEN_FACTORY_MODEL = "glm5.3-flash"
TOKEN_FACTORY_URL = "https://api.sarvam.ai/v2/chat/completions"

# Insurance terms the speaker may say in English even inside an Indian-language question.
DICTATE_VOCABULARY = [
    {"word": w}
    for w in (
        "LIC",
        "policy",
        "premium",
        "sum assured",
        "paid-up",
        "surrender value",
        "maturity",
        "bonus",
        "FAB",
        "endowment",
        "money-back",
        "ULIP",
        "XIRR",
        "break-even",
    )
]


def transcribe_question(
    audio_bytes: bytes,
    filename: str,
    lang_code: str,
    *,
    client: Any,
) -> str:
    """Transcribe a spoken question with Dictate (insurance vocabulary, clean text), falling back to Saaras v4."""
    cfg = get_language(lang_code)
    language_code = cfg.bcp47 if cfg.code != "en" else "en-IN"

    buf = BytesIO(audio_bytes)
    buf.name = filename or "question.webm"
    try:
        res = client.dictate.transcribe(
            file=buf,
            language_code=language_code,
            mode="codemix",
            style={"preset": "clean"},
            vocabulary=DICTATE_VOCABULARY,
        )
        text = (getattr(res, "text", "") or "").strip()
        if text:
            return text
    except Exception:
        pass  # Dictate is best-effort; Saaras v4 remains the fallback STT path.

    buf = BytesIO(audio_bytes)
    buf.name = filename or "question.webm"
    res = client.speech_to_text.transcribe(
        file=buf,
        model=STT_MODEL,
        mode="codemix",
        language_code=language_code,
    )
    return (getattr(res, "transcript", "") or "").strip()


def _token_factory_answer(messages: list[dict[str, str]]) -> str:
    """Fallback grounded answer via a Token Factory open-weight model (glm5.3-flash)."""
    key = (os.environ.get("SARVAM_API_KEY") or "").strip()
    if not key:
        return ""
    res = httpx.post(
        TOKEN_FACTORY_URL,
        headers={"api-subscription-key": key, "Content-Type": "application/json"},
        json={
            "model": TOKEN_FACTORY_MODEL,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 220,
        },
        timeout=30,
    )
    res.raise_for_status()
    data = res.json()
    return (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()


def answer_grounded_question(
    question: str,
    policy: PolicySchema,
    verdict: VerdictResult,
    lang_code: str,
    *,
    client: Any,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
) -> Tuple[str, bytes]:
    """Answer strictly from verified PolicySchema + deterministic VerdictResult (no new math!)."""
    cfg = get_language(lang_code)
    context = {
        "plan_name": policy.plan_name,
        "policy_type": policy.policy_type.value,
        "basic_sum_assured_inr": policy.basic_sum_assured,
        "policy_term_years": policy.policy_term_years,
        "ppt_years": policy.premium_paying_term_years,
        "premium_amount_inr": policy.premium_amount,
        "frequency": policy.premium_frequency.value,
        "elapsed_years": policy.elapsed_years,
        "surrender_value_used_inr": verdict.surrender_value_used,
        "surrender_value_estimated": verdict.surrender_value_estimated,
        "is_new_policy_illustration": verdict.is_new_policy_illustration,
        "floor_maturity_inr": verdict.scenarios["floor"].maturity_value if "floor" in verdict.scenarios else None,
        "base_maturity_inr": verdict.scenarios["base"].maturity_value if "base" in verdict.scenarios else None,
        "upside_maturity_inr": verdict.scenarios["upside"].maturity_value if "upside" in verdict.scenarios else None,
        "overall_xirr_pct": round((verdict.overall_xirr_base or 0.0) * 100.0, 2),
        "breakeven_reinvest_pct": (
            round(verdict.breakeven_reinvest_rate * 100.0, 2)
            if verdict.breakeven_reinvest_rate is not None
            else None
        ),
        "fd_gap_lakhs": verdict.benchmarks["fd"].full_term_opportunity_cost_lakhs if "fd" in verdict.benchmarks else None,
        "nifty_gap_lakhs": verdict.benchmarks["nifty_sip"].full_term_opportunity_cost_lakhs if "nifty_sip" in verdict.benchmarks else None,
        "plain_summary": verdict.plain_summary,
    }

    system = (
        "You are Policy X-ray's educational assistant. Answer the user's question in 2-3 short, plain-English "
        "sentences suitable for text-to-speech. Quote ONLY the exact numbers provided in JSON CONTEXT. "
        "Do NOT calculate new percentages or rupees, do NOT give personalized buy/surrender advice, "
        "NEVER output internal field names or snake_case JSON keys (such as is_new_policy_illustration, "
        "surrender_value_prompt_required, overall_xirr_pct, or breakeven_reinvest_pct) — always phrase "
        "them in natural plain language (e.g. 'this is not a new-policy illustration'), "
        "and if the policy is a new illustration, remind them to enter "
        "their surrender value from the LIC app for a mid-term 3-way comparison."
    )
    messages = [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": f"JSON CONTEXT:\n{json.dumps(context, ensure_ascii=False)}\n\nQUESTION: {question}",
        },
    ]
    try:
        res = client.chat.completions(
            model=QA_MODEL,
            temperature=0.2,
            max_tokens=220,
            messages=messages,
        )
        answer_en = (res.choices[0].message.content or "").strip() or verdict.plain_summary
    except Exception:
        # Sarvam 105B unavailable: fall back to a Token Factory open-weight model (glm5.3-flash).
        try:
            answer_en = _token_factory_answer(messages) or verdict.plain_summary
        except Exception:
            answer_en = verdict.plain_summary
    answer_display = (
        translate_text(answer_en, cfg.code, client=client, cache_dir=cache_dir)
        if cfg.code != "en"
        else answer_en
    )
    wav_bytes, _, _ = synthesize_audio(
        answer_display,
        cfg.code,
        client=client,
        cache_dir=cache_dir,
        translate_from_en=False,
    )
    return answer_display, wav_bytes
